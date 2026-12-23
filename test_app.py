import io
import app as application

def test_home_page():
    response = application.app.test_client().get("/")
    assert response.status_code == 200
    assert b"Upload a leaf image" in response.data

def test_health_endpoint():
    response = application.app.test_client().get("/health")
    assert response.status_code == 200
    assert response.json["status"] == "ok"

def test_rejects_wrong_extension():
    response = application.app.test_client().post(
        "/predict",
        data={"leaf_image": (io.BytesIO(b"not an image"), "notes.txt")},
        content_type="multipart/form-data")
    assert response.status_code == 200
    assert b"Upload a JPG" in response.data
