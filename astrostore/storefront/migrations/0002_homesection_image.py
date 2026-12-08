import catalog.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("storefront", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="homesection",
            name="image",
            field=models.FileField(
                blank=True,
                upload_to="sections/%Y/%m/",
                validators=[catalog.validators.validate_image_upload],
            ),
        ),
    ]
