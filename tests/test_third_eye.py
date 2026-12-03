from core.third_eye import summarize_observation


def test_third_eye_reports_evidence_bounded_observations():
    result = summarize_observation({
        "timestamp": 123.0,
        "camera_active": True,
        "face_count": 1,
        "eyes_detected": 2,
        "motion_score": 9.5,
        "ambient_luminance": 24.0,
    })

    assert result["status"] == "observed"
    assert result["evidence"]["face_count"] == 1
    assert any("reported 1 face" in item for item in result["observations"])
    assert any("pixel change" in item for item in result["observations"])
    assert any("luminance is low" in item for item in result["observations"])
    assert "no identity" in result["limitations"]


def test_third_eye_handles_unavailable_camera_without_scene_claims():
    result = summarize_observation({"camera_active": False, "face_count": 0})

    assert result["status"] == "unavailable"
    assert "no scene inference" in result["observations"][0]


def test_third_eye_avoids_claiming_people_absent_when_detector_reports_none():
    result = summarize_observation({
        "camera_active": True,
        "face_count": 0,
        "motion_score": float("nan"),
    })

    assert "does not establish that no person is present" in result["observations"][0]
    assert all("pixel change" not in item for item in result["observations"])
