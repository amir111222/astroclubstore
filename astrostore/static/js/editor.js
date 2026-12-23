(function () {
  function csrfToken() {
    const field = document.querySelector("[name=csrfmiddlewaretoken]");
    return field ? field.value : "";
  }

  function editorBase() {
    const script = document.querySelector('script[src*="tinymce.min.js"]');
    return script ? script.src.replace(/\/tinymce\.min\.js.*$/, "") : "/static/vendor/tinymce";
  }

  function initEditors() {
    if (!window.tinymce) return;
    const areas = document.querySelectorAll("textarea[data-rich-editor]");
    if (!areas.length) return;
    const uploadUrl = areas[0].getAttribute("data-upload-url");
    const base = editorBase();
    tinymce.init({
      selector: "textarea[data-rich-editor]",
      license_key: "gpl",
      directionality: "rtl",
      language: "fa",
      language_url: base + "/langs/fa.js",
      base_url: base,
      suffix: ".min",
      height: 420,
      menubar: "edit insert view format table tools",
      plugins: "advlist autolink lists link image table code fullscreen wordcount directionality searchreplace visualblocks charmap",
      toolbar: "undo redo | blocks | bold italic underline | alignright aligncenter alignleft | bullist numlist | link image table | forecolor backcolor | ltr rtl | removeformat | code",
      block_formats: "پاراگراف=p;عنوان ۱=h1;عنوان ۲=h2;عنوان ۳=h3;نقل‌قول=blockquote",
      automatic_uploads: true,
      paste_data_images: true,
      images_file_types: "jpeg,jpg,png,gif,webp",
      file_picker_types: "image",
      relative_urls: false,
      convert_urls: false,
      content_css: false,
      content_style: "body{font-family:Vazirmatn,Tahoma,sans-serif;font-size:16px;direction:rtl;line-height:1.8}",
      images_upload_handler: function (blobInfo) {
        return new Promise(function (resolve, reject) {
          if (!uploadUrl) {
            reject("نشانی بارگذاری تصویر تنظیم نشده است.");
            return;
          }
          const data = new FormData();
          data.append("file", blobInfo.blob(), blobInfo.filename());
          data.append("csrfmiddlewaretoken", csrfToken());
          fetch(uploadUrl, {
            method: "POST",
            body: data,
            credentials: "same-origin",
            headers: { "X-CSRFToken": csrfToken() },
          }).then(function (response) {
            return response.json().then(function (payload) {
              return { ok: response.ok, payload: payload };
            });
          }).then(function (result) {
            if (result.ok && result.payload.location) resolve(result.payload.location);
            else reject(result.payload.error || "بارگذاری تصویر ناموفق بود.");
          }).catch(function () {
            reject("بارگذاری تصویر ناموفق بود.");
          });
        });
      },
      file_picker_callback: function (callback, _value, meta) {
        if (meta.filetype !== "image") return;
        const input = document.createElement("input");
        input.type = "file";
        input.accept = "image/jpeg,image/png,image/gif,image/webp";
        input.addEventListener("change", function () {
          const file = input.files && input.files[0];
          if (!file) return;
          const blobCache = tinymce.activeEditor.editorUpload.blobCache;
          const blobInfo = blobCache.create(String(Date.now()), file);
          blobCache.add(blobInfo);
          callback(blobInfo.blobUri(), { title: file.name });
        });
        input.click();
      },
    });
  }

  document.addEventListener("DOMContentLoaded", initEditors);
})();
