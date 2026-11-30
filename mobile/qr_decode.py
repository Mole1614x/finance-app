"""Local QR decoding. Imports native decoder only when requested."""
try:
    from .payment_data import parse_identifier
except ImportError:
    from payment_data import parse_identifier

def decode_image(image):
    import cv2
    import numpy as np
    frame = np.asarray(image)
    if frame.ndim not in (2,3) or frame.size == 0:
        raise ValueError("Invalid camera image")
    detector = cv2.QRCodeDetector()
    # Kivy camera textures may be vertically flipped.
    for candidate in (frame, np.ascontiguousarray(frame[::-1])):
        try:
            text, _, _ = detector.detectAndDecode(candidate)
        except cv2.error as exc:
            raise ValueError("Unable to read a QR code from this image.") from exc
        if text:
            return parse_identifier(text)
    return None

def decode_rgba(pixels, width, height):
    import numpy as np
    if width <= 0 or height <= 0 or width*height > 4000000:
        raise ValueError("Unsupported camera frame dimensions")
    image = np.frombuffer(pixels, dtype=np.uint8).reshape(height,width,4)
    return decode_image(image[:,:,:3].copy())

MAX_GALLERY_BYTES = 8 * 1024 * 1024
MAX_GALLERY_PIXELS = 4_000_000


def decode_gallery_file(path):
    """Read a bounded PNG or JPEG and return a validated ARTH identifier."""
    from io import BytesIO
    from pathlib import Path

    try:
        from PIL import Image, UnidentifiedImageError
        import numpy as np
    except ImportError as exc:
        raise ValueError("Image scanning is unavailable. Paste an ARTH identifier instead.") from exc

    try:
        with Path(path).open("rb") as source:
            data = source.read(MAX_GALLERY_BYTES + 1)
        if len(data) > MAX_GALLERY_BYTES:
            raise ValueError("Choose an image under 8 MiB.")
        with Image.open(BytesIO(data), formats=("PNG", "JPEG")) as image:
            if image.width * image.height > MAX_GALLERY_PIXELS:
                raise ValueError("Choose an image with at most 4 megapixels.")
            frame = np.asarray(image.convert("L"))
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError) as exc:
        raise ValueError("Choose a readable PNG or JPEG image.") from exc

    try:
        identifier = decode_image(frame)
    except ImportError as exc:
        raise ValueError("QR decoding is unavailable. Paste an ARTH identifier instead.") from exc
    if identifier is None:
        raise ValueError("No QR code found in the selected image.")
    return identifier
