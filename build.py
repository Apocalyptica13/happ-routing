#!/usr/bin/env python3

import argparse
import base64
import json
import re
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

SOURCE = "https://raw.githubusercontent.com/hydraponique/roscomvpn-routing/refs/heads/main/HAPP/DEFAULT.DEEPLINK"
ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "dist" / "happ-routing.json"
GROUPS = ("DirectSites", "ProxySites", "BlockSites")
DOMAIN = re.compile(
    r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+"
    r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
)


def domain_rule(raw):
    prefix, sep, domain = raw.strip().partition(":")
    if not sep:
        prefix, domain = "domain", prefix
    if prefix not in {"domain", "full"}:
        raise ValueError(f"Неизвестный тип домена: {raw!r}")
    domain = domain.rstrip(".").encode("idna").decode("ascii").lower()
    if len(domain) > 253 or not DOMAIN.fullmatch(domain):
        raise ValueError(f"Ожидается доменное имя: {raw!r}")
    return f"{prefix}:{domain}"


def entries(profile, key):
    values = profile.get(key, [])
    if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
        raise ValueError(f"{key} должен быть массивом строк")
    return values


def merge(upstream, local):
    name = local.get("Name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Укажи постоянное имя профиля в поле Name")
    extra = set(local) - {"Name", *GROUPS}
    if extra:
        raise ValueError(f"Неизвестные поля local.json: {sorted(extra)}")
    for key in ("Geoipurl", "Geositeurl"):
        if not isinstance(upstream.get(key), str) or not upstream[key].startswith("https://"):
            raise ValueError(f"Некорректный {key} в базовом профиле")
    result = dict(upstream, Name=name.strip())
    owners = {}
    for key in GROUPS:
        for item in entries(local, key):
            rule = domain_rule(item)
            if owners.setdefault(rule, key) != key:
                raise ValueError(f"{rule} указан в нескольких локальных списках")
    for key in GROUPS:
        inherited = {}
        for item in entries(upstream, key):
            match = item if ":" in item else f"domain:{item}"
            if owners.get(match, key) == key:
                inherited.setdefault(match, item)
        for rule, group in owners.items():
            if group == key:
                inherited[rule] = rule
        result[key] = list(inherited.values())
    return result


def json_object(data):
    value = json.loads(data)
    if not isinstance(value, dict):
        raise ValueError("Ожидается объект JSON")
    return value


def decode_source(data):
    payload = data.strip()
    for prefix in (b"happ://routing/onadd/", b"happ://routing/add/"):
        if payload.startswith(prefix):
            encoded = payload[len(prefix):]
            encoded += b"=" * (-len(encoded) % 4)
            return json_object(base64.b64decode(encoded, altchars=b"-_", validate=True))
    if payload.startswith(b"{"):
        return json_object(payload)
    raise ValueError("Ожидается профиль Happ в формате deeplink или JSON")


def fetch_source():
    limit = 256 * 1024
    with urlopen(SOURCE, timeout=25) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Превышен размер исходного профиля")
    return data


def check_header_size(profile):
    compact = json.dumps(profile, ensure_ascii=False, separators=(",", ":"))
    # Account for additional escaping applied by Go's encoding/json.
    for character in ("<", ">", "&", "\u2028", "\u2029"):
        compact = compact.replace(character, f"\\u{ord(character):04x}")
    header = b"happ://routing/onadd/" + base64.b64encode(compact.encode())
    if len(header) > 8 * 1024:
        raise ValueError("Профиль превышает лимит заголовка Routing в 3x-ui")


def build(source_file):
    upstream = decode_source(source_file.read_bytes() if source_file else fetch_source())
    local = json_object((ROOT / "local.json").read_bytes())
    profile = merge(upstream, local)
    upstream_version = int(profile.pop("LastUpdated", 0) or 0)
    previous_version = 0
    if OUTPUT.exists():
        previous = json_object(OUTPUT.read_bytes())
        previous_version = int(previous.pop("LastUpdated"))
        if previous == profile and previous_version >= upstream_version:
            print("Профиль уже актуален")
            return
    profile["LastUpdated"] = str(max(int(time.time()), upstream_version, previous_version + 1))
    check_header_size(profile)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    contents = json.dumps(profile, ensure_ascii=False, indent=2) + "\n"
    temporary = OUTPUT.with_suffix(".tmp")
    temporary.write_text(contents, encoding="utf-8")
    temporary.replace(OUTPUT)
    print(f"Собран {OUTPUT.relative_to(ROOT)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-file", type=Path, help="Собрать из локальной копии профиля RoscomVPN")
    args = parser.parse_args()
    try:
        build(args.source_file)
    except (ValueError, OSError, URLError) as error:
        parser.exit(1, f"Ошибка сборки: {error}\n")


if __name__ == "__main__":
    main()
