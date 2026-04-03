from pathlib import Path


def upload(client, sample_image_bytes, name, designer="Navya"):
    return client.post(
        "/upload",
        files={"image": (name, sample_image_bytes, "image/jpeg")},
        data={"designer": designer, "annotation_tags": "market, embroidery", "annotation_notes": "Observed during store visit"},
        follow_redirects=False,
    )



def test_location_and_time_filters_work(client, sample_image_bytes):
    upload(client, sample_image_bytes, "street_jacket.jpg")
    upload(client, sample_image_bytes, "embroidered_top.jpg")

    response = client.get("/api/images", params={"location_country": "United States", "captured_year": "2026"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["count"] == 2

    response = client.get("/api/images", params={"garment_type": "jacket"})
    payload = response.json()
    assert payload["count"] == 1
    assert payload["items"][0]["attributes"]["garment_type"] == "jacket"
