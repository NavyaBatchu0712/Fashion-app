def test_upload_classify_and_filter_flow(client, sample_image_bytes):
    upload_response = client.post(
        "/upload",
        files={"image": ("embroidered_top.jpg", sample_image_bytes, "image/jpeg")},
        data={
            "designer": "Navya Krishna",
            "annotation_tags": "artisan, neckline",
            "annotation_notes": "Strong handcrafted detail",
        },
        follow_redirects=True,
    )
    assert upload_response.status_code == 200
    assert "embroidered_top.jpg" in upload_response.text
    assert "Designer Annotations" in upload_response.text

    search_response = client.get("/api/images", params={"q": "artisan"})
    assert search_response.status_code == 200
    payload = search_response.json()
    assert payload["count"] == 1
    assert payload["items"][0]["annotations"]["tags"] == ["artisan", "neckline"]

    filter_response = client.get("/api/images", params={"garment_type": "top", "style": "bohemian"})
    assert filter_response.status_code == 200
    assert filter_response.json()["count"] == 1
