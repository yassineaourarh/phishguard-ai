"""
Integrity tests for config.py.

They guarantee the configuration stays internally consistent: every red flag
referenced by a phishing theme must have a defined scoring weight, every
difficulty preset must be well-formed, and detection thresholds must stay
ordered. Cheap to run, but they catch a whole class of silent typos.
"""
import config


def test_theme_red_flags_have_defined_weights():
    valid_flags = set(config.FLAG_WEIGHTS.keys())
    for theme_id, theme in config.PHISHING_THEMES.items():
        for flag in theme["red_flags"]:
            assert flag in valid_flags, f"{theme_id}: unknown red flag '{flag}'"


def test_flag_weights_are_positive_ints():
    for flag, weight in config.FLAG_WEIGHTS.items():
        assert isinstance(weight, int) and weight > 0, flag


def test_difficulty_settings_are_well_formed():
    for level, settings in config.DIFFICULTY_SETTINGS.items():
        assert "click_multiplier" in settings
        assert "num_red_flags" in settings
        low, high = settings["num_red_flags"]
        assert 0 < low <= high


def test_detection_thresholds_are_ordered():
    t = config.METRICS_THRESHOLDS
    assert t["poor_detection"] < t["good_detection"] < t["excellent_detection"]


def test_default_profiles_have_valid_probabilities():
    for name, profile in config.DEFAULT_PROFILES.items():
        for key in ("open", "click"):
            assert 0.0 <= profile[key] <= 1.0, f"{name}.{key} out of range"
