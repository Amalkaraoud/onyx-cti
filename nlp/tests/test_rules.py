from onyx_nlp.iocs import extract, refang
from onyx_nlp.text import MAX_SENTENCES, sentences


def test_refang_restores_defanged_spellings():
    assert refang("hxxp://bad[.]example[://]x a[at]b") == "http://bad.example://x a@b"


def test_extract_reads_defanged_indicators_once_in_order():
    text = "Beacon to 192.0.2[.]7 then hxxps://evil[.]example/a. Again 192.0.2.7, see cve-2024-12345 and T1003.001."
    assert extract(text) == [
        {"kind": "ipv4", "value": "192.0.2.7"},
        {"kind": "url", "value": "https://evil.example/a"},
        {"kind": "cve", "value": "CVE-2024-12345"},
        {"kind": "attack_id", "value": "T1003.001"},
    ]


def test_extract_rejects_impossible_addresses_and_versions():
    assert extract("version 1.2.3.4.5 and 999.1.1.1") == []


def test_hash_kind_follows_length():
    found = extract(f"{'a' * 32} {'b' * 40} {'c' * 64}")
    assert [f["kind"] for f in found] == ["md5", "sha1", "sha256"]


def test_sentences_split_and_are_bounded():
    assert sentences("One two three. Four five six!\nshort\nSeven eight nine") == [
        "One two three.",
        "Four five six!",
        "Seven eight nine",
    ]
    assert len(sentences("a b c. " * 500)) <= MAX_SENTENCES


def test_browser_bridge_prepares_reports_and_forwards_other_operations():
    import json

    from onyx_nlp.report import handle_with_reports

    handle = handle_with_reports(lambda message: "forwarded")
    assert handle('{"op": "version"}') == "forwarded"
    result = json.loads(handle('{"op": "report", "text": "It calls 192.0.2.1 every hour."}'))["result"]
    assert result["indicators"] == [{"kind": "ipv4", "value": "192.0.2.1"}]
    assert len(result["sentences"]) == 1
