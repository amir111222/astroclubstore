from datetime import timedelta
from unittest.mock import patch
from urllib.error import HTTPError

from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .forms import OTPForm, ProfileForm
from .models import Address, OTPChallenge, User
from .phone import normalize_phone
from .providers import SMSProviderError, send_verification_code
from .services import OTPRateLimited, request_otp, verify_otp


class PhoneAndFormTests(SimpleTestCase):
    def test_normalizes_iranian_digit_styles_and_prefixes(self):
        self.assertEqual(normalize_phone("۰۹۱۲ ۱۲۳ ۴۵۶۷"), "+989121234567")
        self.assertEqual(normalize_phone("+989121234567"), "+989121234567")
        self.assertEqual(normalize_phone("00989121234567"), "+989121234567")

    def test_rejects_non_iranian_or_incomplete_phone(self):
        with self.assertRaises(ValueError):
            normalize_phone("12345")

    def test_otp_form_normalizes_persian_digits(self):
        form = OTPForm({"code": "۱۲۳۴۵۶"})
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["code"], "123456")


class OTPServiceTests(TestCase):
    @override_settings(OTP_RESEND_COOLDOWN_SECONDS=60)
    @patch("account.services.send_verification_code")
    def test_request_stores_only_digest_and_verifies_once(self, send_code):
        challenge = request_otp("09121234567", "127.0.0.1")
        delivered_code = send_code.call_args.args[1]
        challenge.refresh_from_db()
        self.assertTrue(challenge.delivered)
        self.assertNotEqual(challenge.code_digest, delivered_code)
        self.assertTrue(verify_otp(challenge.phone_number, delivered_code, "127.0.0.1"))
        challenge.refresh_from_db()
        self.assertIsNotNone(challenge.consumed_at)
        self.assertFalse(verify_otp(challenge.phone_number, delivered_code, "127.0.0.1"))

    @patch("account.services.send_verification_code")
    def test_expired_otp_is_rejected(self, send_code):
        challenge = request_otp("09121234567")
        challenge.expires_at = timezone.now() - timedelta(seconds=1)
        challenge.save(update_fields=("expires_at",))
        self.assertFalse(verify_otp(challenge.phone_number, send_code.call_args.args[1]))

    @override_settings(OTP_MAX_ATTEMPTS=5)
    @patch("account.services.send_verification_code")
    def test_attempt_limit_prevents_later_correct_code(self, send_code):
        challenge = request_otp("09121234567")
        correct_code = send_code.call_args.args[1]
        wrong_code = "000001" if correct_code != "000001" else "000002"
        for _ in range(5):
            self.assertFalse(verify_otp(challenge.phone_number, wrong_code))
        self.assertFalse(verify_otp(challenge.phone_number, correct_code))

    @patch("account.services.send_verification_code")
    def test_resend_cooldown_is_enforced(self, send_code):
        request_otp("09121234567")
        with self.assertRaises(OTPRateLimited):
            request_otp("09121234567")
        self.assertEqual(send_code.call_count, 1)

    @override_settings(KAVENEGAR_API_KEY="", KAVENEGAR_OTP_TEMPLATE="", DEBUG=False)
    def test_sms_provider_never_simulates_delivery_without_credentials(self):
        with self.assertRaises(SMSProviderError):
            send_verification_code("+989121234567", "123456")

    @override_settings(
        KAVENEGAR_API_KEY="test-key",
        KAVENEGAR_OTP_TEMPLATE="verify",
        KAVENEGAR_API_BASE_URL="https://api.kavenegar.com/v1",
        KAVENEGAR_OTP_TYPE="sms",
        DEBUG=False,
        OTP_CONSOLE_FALLBACK=False,
    )
    @patch("account.providers.urlopen")
    def test_kavenegar_lookup_sends_local_phone_and_template(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.read.return_value = b'{"return":{"status":200,"message":"OK"},"entries":[{}]}'
        self.assertTrue(send_verification_code("+989121234567", "123456"))
        request = urlopen.call_args.args[0]
        self.assertIn("/v1/test-key/verify/lookup.json?", request.full_url)
        self.assertIn("receptor=09121234567", request.full_url)
        self.assertIn("token=123456", request.full_url)
        self.assertIn("template=verify", request.full_url)
        self.assertIn("type=sms", request.full_url)

    @override_settings(
        KAVENEGAR_API_KEY="test-key",
        KAVENEGAR_OTP_TEMPLATE="welcome",
        DEBUG=False,
        OTP_CONSOLE_FALLBACK=False,
    )
    @patch("account.providers.urlopen")
    def test_kavenegar_maps_lookup_status_to_safe_error(self, urlopen):
        error = HTTPError(
            "https://api.kavenegar.com/v1/test-key/verify/lookup.json",
            424,
            "template",
            hdrs={},
            fp=None,
        )
        error.read = lambda: b'{"return":{"status":424,"message":"template"}}'
        urlopen.side_effect = error
        with self.assertRaises(SMSProviderError) as ctx:
            send_verification_code("09121234567", "654321")
        self.assertNotIn("welcome", str(ctx.exception))
        self.assertIn("کاوه‌نگار", str(ctx.exception))

    @override_settings(
        KAVENEGAR_API_KEY="test-key",
        KAVENEGAR_OTP_TEMPLATE="verify",
        DEBUG=False,
        OTP_CONSOLE_FALLBACK=False,
    )
    @patch("account.providers.urlopen")
    def test_kavenegar_maps_insufficient_credit(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.read.return_value = b'{"return":{"status":418,"message":"credit"}}'
        with self.assertRaises(SMSProviderError) as ctx:
            send_verification_code("09121234567", "123456")
        self.assertIn("اعتبار", str(ctx.exception))
        self.assertNotIn("credit", str(ctx.exception))


class AccountViewTests(TestCase):
    @patch("account.views.request_otp")
    @patch("account.views.verify_otp", return_value=True)
    def test_first_login_creates_account_persists_session_and_logout_revokes_it(self, verify_code, request_code):
        response = self.client.post(reverse("account:login"), {
            "phone_number": "۰۹۱۲۱۲۳۴۵۶۷",
            "remember_me": "on",
        })
        self.assertRedirects(response, reverse("account:verify"))
        self.assertTrue(request_code.called)
        response = self.client.post(reverse("account:verify"), {"code": "۱۲۳۴۵۶"})
        user = User.objects.get(phone_number="+989121234567")
        self.assertRedirects(response, reverse("storefront:home"))
        self.assertEqual(int(self.client.session.get_expiry_age()), 60 * 60 * 24 * 30)
        self.assertEqual(int(self.client.session.get("_auth_user_id")), user.pk)
        response = self.client.post(reverse("account:logout"))
        self.assertRedirects(response, reverse("storefront:home"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_verified_phone_cannot_be_changed_in_profile_form(self):
        self.assertNotIn("phone_number", ProfileForm().fields)

    def test_customer_cannot_edit_another_users_address(self):
        owner = User.objects.create_user(phone_number="09121234567")
        other = User.objects.create_user(phone_number="09121111111")
        address = Address.objects.create(
            user=owner, recipient_name="مشتری", recipient_phone="09121234567",
            province="تهران", city="تهران", postal_code="1234567890", address="خیابان نمونه",
        )
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse("account:address_edit", args=(address.pk,))).status_code, 404)

    def test_address_save_honors_checkout_next(self):
        user = User.objects.create_user(phone_number="09121234567")
        self.client.force_login(user)
        checkout = reverse("commerce:checkout")
        response = self.client.post(reverse("account:addresses"), {
            "next": checkout,
            "recipient_name": "گیرنده",
            "recipient_phone": "09121234567",
            "province": "تهران",
            "city": "تهران",
            "postal_code": "1234567890",
            "address": "خیابان نمونه",
        })
        self.assertRedirects(response, checkout, fetch_redirect_response=False)
        self.assertTrue(Address.objects.filter(user=user, address="خیابان نمونه").exists())

    def test_deleting_default_address_promotes_another_address(self):
        user = User.objects.create_user(phone_number="09121234567")
        first = Address.objects.create(
            user=user, recipient_name="اول", recipient_phone="09121234567", province="تهران",
            city="تهران", postal_code="1234567890", address="نشانی اول", is_default=True,
        )
        second = Address.objects.create(
            user=user, recipient_name="دوم", recipient_phone="09121234567", province="تهران",
            city="تهران", postal_code="1234567890", address="نشانی دوم",
        )
        self.client.force_login(user)
        self.client.post(reverse("account:address_delete", args=(first.pk,)))
        second.refresh_from_db()
        self.assertTrue(second.is_default)
