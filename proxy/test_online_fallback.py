from proxy.online_fallback import pick_fallback_candidate


def test_picks_exact_title_and_artist():
    candidates = [
        {"title": "晴天", "artist": "林俊杰", "duration_s": 269},
        {"title": "晴天", "artist": "周杰伦", "duration_s": 269},
    ]
    hit = pick_fallback_candidate("晴天", "周杰伦", 269, candidates)
    assert hit is not None and hit["artist"] == "周杰伦"


def test_rejects_same_title_wrong_artist():
    candidates = [{"title": "晴天", "artist": "林俊杰", "duration_s": 269}]
    assert pick_fallback_candidate("晴天", "周杰伦", 269, candidates) is None


def test_normalizes_punctuation_and_case():
    candidates = [{"title": "A-Lin 给我一个理由忘记", "artist": "A-Lin / 彭佳慧"}]
    hit = pick_fallback_candidate("A-Lin给我一个理由忘记", "A-Lin", 260, candidates)
    assert hit is candidates[0]


def test_does_not_strip_live_version_marker():
    candidates = [{"title": "晴天 (Live)", "artist": "周杰伦", "duration_s": 269}]
    assert pick_fallback_candidate("晴天", "周杰伦", 269, candidates) is None


def test_missing_artist_is_a_weaker_but_valid_match():
    candidates = [{"title": "晴天", "duration_s": 269}]
    hit = pick_fallback_candidate("晴天", "周杰伦", 269, candidates)
    assert hit is candidates[0]
