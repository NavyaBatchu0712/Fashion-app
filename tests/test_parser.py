from app.parser import parse_model_output


def test_parse_model_output_extracts_json_and_lists():
    raw = '''
    Here is the result:
    {
      "description": "An embroidered cotton top in cream and red tones.",
      "attributes": {
        "garment_type": "top",
        "style": "bohemian",
        "material": "cotton",
        "color_palette": "cream, red",
        "pattern": "embroidered",
        "trend_notes": ["artisan detailing", "handcrafted feel"]
      }
    }
    '''
    result = parse_model_output(raw)
    assert result.description.startswith("An embroidered cotton top")
    assert result.attributes.garment_type == "top"
    assert result.attributes.color_palette == ["cream", "red"]
    assert result.attributes.trend_notes == ["artisan detailing", "handcrafted feel"]
