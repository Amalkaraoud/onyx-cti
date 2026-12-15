"""Canonicalization must make equivalent spellings of an indicator identical."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from onyx_core.intel.indicators import IndicatorError, canonicalize, defang, detect, refang, tld_of


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("hxxp://Evil[.]COM/path#frag", "http://evil.com/path"),
        ("https://evil.com:443", "https://evil.com/"),
        ("http://evil.com:8080/a?b=1", "http://evil.com:8080/a?b=1"),
        ("http://[2001:db8::1]/x", "http://[2001:db8::1]/x"),
        ("http://010.001.002.003/", "http://10.1.2.3/"),
    ],
)
def test_url_canonical(raw, expected):
    assert canonicalize("url", raw).value == expected


@pytest.mark.parametrize(
    "t,raw,expected",
    [
        ("ipv4", "192.168.001.010", "192.168.1.10"),
        ("ipv4", "8.8.8.8:53", "8.8.8.8"),
        ("ipv6", "2001:0DB8:0000::0001", "2001:db8::1"),
        ("domain", "EXAMPLE[.]com.", "example.com"),
        ("domain", "bücher.de", "xn--bcher-kva.de"),
        ("sha256", "A" * 64, "a" * 64),
        ("md5", "D41D8CD98F00B204E9800998ECF8427E", "d41d8cd98f00b204e9800998ecf8427e"),
        ("cve", "cve-2024-3400", "CVE-2024-3400"),
        ("email", "Bad.Actor@Evil[.]Com", "Bad.Actor@evil.com"),
    ],
)
def test_canonical_forms(t, raw, expected):
    assert canonicalize(t, raw).value == expected


@pytest.mark.parametrize(
    "t,raw",
    [
        ("ipv4", "300.1.1.1"),
        ("ipv4", "2001:db8::1"),
        ("ipv6", "1.2.3.4"),
        ("domain", "localhost"),
        ("domain", "-bad-.com"),
        ("domain", "a.123"),
        ("url", "javascript:alert(1)"),
        ("url", "http:///nohost"),
        ("sha256", "z" * 64),
        ("md5", "abc"),
        ("cve", "CVE-24-1"),
        ("email", "no-at-sign"),
        ("nope", "x"),
        ("ipv4", ""),
        ("domain", "a" * 5000),
    ],
)
def test_rejects_invalid(t, raw):
    with pytest.raises(IndicatorError):
        canonicalize(t, raw)


@pytest.mark.parametrize(
    "raw,t",
    [
        ("8.8.8.8", "ipv4"),
        ("::1", "ipv6"),
        ("e" * 64, "sha256"),
        ("e" * 40, "sha1"),
        ("e" * 32, "md5"),
        ("CVE-2021-44228", "cve"),
        ("hxxps://x[.]org/a", "url"),
        ("a@b.org", "email"),
        ("example.org", "domain"),
    ],
)
def test_detect(raw, t):
    assert detect(raw).type == t


def test_key_and_helpers():
    ind = canonicalize("domain", "Example.com")
    assert ind.key == "domain:example.com"
    assert refang("evil[.]com") == "evil.com"
    assert "[.]" in defang("http://evil.com") and defang("http://evil.com").startswith("hxxp")
    assert tld_of("http://a.b.co.uk/x") == ".uk"
    assert tld_of("example.com") == ".com"
    assert tld_of("nodot") == "default"


@given(st.ip_addresses(v=4))
def test_ipv4_roundtrip_idempotent(ip):
    once = canonicalize("ipv4", str(ip)).value
    assert canonicalize("ipv4", once).value == once


@given(st.from_regex(r"[a-z][a-z0-9]{0,20}\.(com|org|net)", fullmatch=True))
def test_domain_case_insensitive(d):
    assert canonicalize("domain", d.upper()).value == canonicalize("domain", d).value == d
