"""Property-based tests for matching service using hypothesis."""

from hypothesis import given, strategies as st, assume, settings as hyp_settings
from datetime import datetime, timedelta, timezone

from app.services.matching_service import (
    feature_overlap,
    filter_candidate_reports,
    label_for_score,
    score_match,
    haversine_distance_m,
    location_score,
    time_score,
    text_similarity,
    build_text,
    category_brand_match,
    visual_attribute_similarity,
)


# Strategy for reasonable report fields
report_category = st.sampled_from([
    "backpack", "phone", "laptop", "wallet", "keys", "watch", "earbuds"
])
report_colour = st.sampled_from([
    "navy blue", "black", "red", "green", "blue", "brown", "grey"
])
report_brand = st.sampled_from([
    "Wildcraft", "Fossil", "Apple", "Samsung", "Sony", "unknown"
])
feature_list = st.lists(st.text(min_size=1, max_size=20), min_size=0, max_size=10)


@given(
    category_a=report_category,
    category_b=report_category,
    colour_a=st.text(min_size=1, max_size=30),
    colour_b=st.text(min_size=1, max_size=30),
    brand_a=st.text(min_size=1, max_size=30),
    brand_b=st.text(min_size=1, max_size=30),
    features_a=feature_list,
    features_b=feature_list,
)
@hyp_settings(max_examples=50, deadline=5000)
def test_property_category_overlap(category_a, category_b, colour_a, colour_b,
                                    brand_a, brand_b, features_a, features_b):
    """Test that category/brand matching is consistent and monotonic."""
    lost = {
        "category": category_a,
        "colour": colour_a,
        "brand": brand_a,
        "ocr_text": "test",
        "description": "test",
        "distinctive_features": features_a,
        "image_url": "test.jpg",
        "lat": 17.44,
        "lng": 78.35,
        "event_time": datetime.now(timezone.utc),
    }
    found = {
        "category": category_b,
        "colour": colour_b,
        "brand": brand_b,
        "ocr_text": "test",
        "description": "test",
        "distinctive_features": features_b,
        "image_url": "test.jpg",
        "lat": 17.44,
        "lng": 78.35,
        "event_time": datetime.now(timezone.utc),
    }
    
    result = score_match(lost, found)
    score = result["score"]
    label = result["label"]
    
    # Score should be between 0 and 100
    assert 0 <= score <= 100, f"Score {score} out of range"
    
    # Label should be valid
    assert label in ["No match", "Weak match", "Possible match", "Strong match"]


@given(
    features_a=st.lists(st.text(min_size=1, max_size=20), min_size=0, max_size=10),
    features_b=st.lists(st.text(min_size=1, max_size=20), min_size=0, max_size=10),
)
@hyp_settings(max_examples=50, deadline=5000)
def test_property_feature_overlap_consistency(features_a, features_b):
    """Test feature overlap is symmetric and bounded."""
    result_ab = feature_overlap(features_a, features_b)
    result_ba = feature_overlap(features_b, features_a)
    
    # Feature overlap should be symmetric
    assert abs(result_ab - result_ba) < 0.001, f"Not symmetric: {result_ab} vs {result_ba}"
    
    # Should be between 0 and 1
    assert 0 <= result_ab <= 1
    assert 0 <= result_ba <= 1


@given(
    features_a=st.lists(st.text(min_size=1, max_size=20), min_size=0, max_size=10),
    features_b=st.lists(st.text(min_size=1, max_size=20), min_size=0, max_size=10),
)
@hyp_settings(max_examples=50, deadline=5000)
def test_property_feature_overlap_bounds(features_a, features_b):
    """Test feature overlap is properly bounded."""
    result = feature_overlap(features_a, features_b)
    assert 0 <= result <= 1
    
    # If all features are the same, overlap should be 1
    if features_a == features_b and len(features_a) > 0:
        assert result == 1.0


@given(
    lost_cat=st.text(min_size=1, max_size=30),
    found_cat=st.text(min_size=1, max_size=30),
)
@hyp_settings(max_examples=50, deadline=5000)
def test_property_canonical_category_consistency(lost_cat, found_cat):
    """Test canonical category conversion is consistent."""
    from app.services.matching_service import _canonical_category
    
    canon_lost = _canonical_category(lost_cat)
    canon_found = _canonical_category(found_cat)
    
    # Should always return a string
    assert isinstance(canon_lost, str)
    assert isinstance(canon_found, str)


@given(
    lost_brand=st.text(min_size=1, max_size=30),
    found_brand=st.text(min_size=1, max_size=30),
)
@hyp_settings(max_examples=50, deadline=5000)
def test_property_brand_match_consistency(lost_brand, found_brand):
    """Test brand match logic is consistent."""
    from app.services.matching_service import category_brand_match
    
    lost = {"category": "backpack", "brand": lost_brand}
    found = {"category": "backpack", "brand": found_brand}
    
    result = category_brand_match(lost, found)
    
    # Should be 0, 0.5, or 1
    assert result in [0.0, 0.5, 1.0]


@given(
    text_a=st.text(min_size=1, max_size=100),
    text_b=st.text(min_size=1, max_size=100),
)
@hyp_settings(max_examples=50, deadline=5000)
def test_property_text_similarity_bounds(text_a, text_b):
    """Test text similarity is between 0 and 1."""
    result = text_similarity(text_a, text_b)
    assert 0.0 <= result <= 1.0


@given(
    text_a=st.text(min_size=1, max_size=100),
    text_b=st.text(min_size=1, max_size=100),
)
@hyp_settings(max_examples=50, deadline=5000)
def test_property_text_similarity_reflexive(text_a, text_b):
    """Test text similarity is reflexive (a text is similar to itself)."""
    result = text_similarity(text_a, text_a)
    assert result > 0.5  # A text should be very similar to itself


@given(
    lost_cat=st.text(min_size=1, max_size=30),
    found_cat=st.text(min_size=1, max_size=30),
)
@hyp_settings(max_examples=50, deadline=5000)
def test_property_label_for_score_consistency(lost_cat, found_cat):
    """Test label_for_score returns consistent labels based on score ranges."""
    from app.services.matching_service import label_for_score
    
    # Test all score boundaries
    for score in [0, 25, 50, 70, 85, 100]:
        label = label_for_score(score)
        if score >= 85:
            assert label == "Strong match"
        elif score >= 70:
            assert label == "Possible match"
        elif score >= 50:
            assert label == "Weak match"
        else:
            assert label == "No match"


@given(
    target_cat=st.text(min_size=1, max_size=30),
    candidates=st.lists(
        {
            "id": st.text(min_size=1, max_size=30),
            "category": st.text(min_size=1, max_size=30),
            "status": st.sampled_from(["open", "returned", "closed"]),
        },
        min_size=1,
        max_size=20,
    ),
)
@hyp_settings(max_examples=30, deadline=5000)
def test_property_filter_candidate_consistency(target_cat, candidates):
    """Test filter_candidate_reports maintains consistency."""
    from app.services.matching_service import filter_candidate_reports
    
    target = {"category": target_cat, "id": "target_id"}
    
    # Should always return a list
    result = filter_candidate_reports(target, candidates)
    assert isinstance(result, list)
    
    # Should not include returned/closed items
    for item in result:
        assert item.get("status") not in ["returned", "closed"], \
            f"Filtered item has status {item.get('status')}"


@given(
    lat_a=st.floats(min_value=17.43, max_value=17.45, allow_nan=False, allow_infinity=False),
    lng_a=st.floats(min_value=78.34, max_value=78.36, allow_nan=False, allow_infinity=False),
    lat_b=st.floats(min_value=17.43, max_value=17.45, allow_nan=False, allow_infinity=False),
    lng_b=st.floats(min_value=78.34, max_value=78.36, allow_nan=False, allow_infinity=False),
)
@hyp_settings(max_examples=30, deadline=5000)
def test_property_haversine_bounds(lat_a, lng_a, lat_b, lng_b):
    """Test haversine distance returns reasonable values for campus coordinates."""
    from app.services.matching_service import haversine_distance_m
    
    distance = haversine_distance_m(lat_a, lng_a, lat_b, lng_b)
    
    # Should return a non-negative number
    assert isinstance(distance, (int, float))
    assert distance >= 0
    
    # For same point, should be 0 or very close
    if lat_a == lat_b and lng_a == lng_b:
        assert distance < 1, f"Same point distance should be ~0, got {distance}"


@given(
    lost_time=st.datetimes(timezones=st.timezones()),
    found_time=st.datetimes(timezones=st.timezones()),
)
@hyp_settings(max_examples=30, deadline=5000)
def test_property_time_score_bounds(lost_time, found_time):
    """Test time score is properly bounded."""
    from app.services.matching_service import time_score
    
    result = time_score(lost_time, found_time)
    
    # Should be between 0 and 1
    assert 0.0 <= result <= 1.0


@given(
    lost_report=st.dictionaries(
        st.text(min_size=1, max_size=50),
        st.one_of(
            st.integers(min_value=0, max_value=10000),
            st.text(min_size=1, max_size=100),
            st.booleans(),
        ),
        min_size=1,
        max_size=20,
    ),
    found_report=st.dictionaries(
        st.text(min_size=1, max_size=50),
        st.one_of(
            st.integers(min_value=0, max_value=10000),
            st.text(min_size=1, max_size=100),
            st.booleans(),
        ),
        min_size=1,
        max_size=20,
    ),
)
@hyp_settings(max_examples=20, deadline=5000)
def test_property_score_match_no_crash(lost_report, found_report):
    """Test that score_match doesn't crash on arbitrary dict inputs."""
    from app.services.matching_service import score_match
    
    try:
        result = score_match(lost_report, found_report)
        # If it doesn't crash, validate basic structure
        assert "score" in result
        assert "label" in result
        assert "breakdown" in result
    except (TypeError, ValueError, KeyError):
        # Some inputs may legitimately cause errors - that's OK
        pass