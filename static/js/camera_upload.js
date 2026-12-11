document.addEventListener("DOMContentLoaded", function () {
    const mainPhotoInput = document.getElementById("id_photo");
    const mobileCameraInput = document.getElementById("mobileCameraInput");
    const btnGallery = document.getElementById("btnGalleryPhoto");
    const btnCamera = document.getElementById("btnCameraPhoto");
    const previewContainer = document.getElementById("photoPreviewContainer");
    const previewImg = document.getElementById("photoPreviewImg");
    const webcamBox = document.getElementById("webcamBox");
    const webcamVideo = document.getElementById("webcamVideo");
    const btnCaptureWebcam = document.getElementById("btnCaptureWebcam");
    const btnCloseWebcam = document.getElementById("btnCloseWebcam");
    let mediaStream = null;

    if (!mainPhotoInput || !btnGallery || !btnCamera) return;

    function showPreview(file) {
        if (!file) return;
        const reader = new FileReader();
        reader.onload = function (e) {
            previewImg.src = e.target.result;
            previewContainer.classList.remove("d-none");
        };
        reader.readAsDataURL(file);
    }

    function stopWebcam() {
        if (mediaStream) {
            mediaStream.getTracks().forEach(t => t.stop());
            mediaStream = null;
        }
        webcamBox.classList.add("d-none");
    }

    btnGallery.addEventListener("click", function () {
        stopWebcam();
        mainPhotoInput.click();
    });

    mainPhotoInput.addEventListener("change", function () {
        const file = Array.from(this.files).shift();
        if (file) showPreview(file);
    });

    btnCamera.addEventListener("click", async function () {
        const isMobile = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent);
        if (isMobile) {
            mobileCameraInput.click();
            return;
        }
        if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
            try {
                mediaStream = await navigator.mediaDevices.getUserMedia({
                    video: { facingMode: "environment" },
                    audio: false
                });
                webcamVideo.srcObject = mediaStream;
                webcamBox.classList.remove("d-none");
            } catch (err) {
                mobileCameraInput.click();
            }
        } else {
            mobileCameraInput.click();
        }
    });

    btnCaptureWebcam.addEventListener("click", function () {
        const canvas = document.createElement("canvas");
        canvas.width = webcamVideo.videoWidth || 640;
        canvas.height = webcamVideo.videoHeight || 480;
        canvas.getContext("2d").drawImage(webcamVideo, 0, 0, canvas.width, canvas.height);

        canvas.toBlob(function (blob) {
            const file = new File([blob], "captura_camara.jpg", { type: "image/jpeg" });
            const dt = new DataTransfer();
            dt.items.add(file);
            mainPhotoInput.files = dt.files;
            showPreview(file);
            stopWebcam();
        }, "image/jpeg", 0.9);
    });

    btnCloseWebcam.addEventListener("click", stopWebcam);

    mobileCameraInput.addEventListener("change", function () {
        const file = Array.from(this.files).shift();
        if (file) {
            const dt = new DataTransfer();
            dt.items.add(file);
            mainPhotoInput.files = dt.files;
            showPreview(file);
        }
    });
});
