import re


def get_session(auth):
    val = None
    if auth.get("sess"):
        val = re.sub(r"^sess=", "", str(auth.get("sess")).strip())
    cookie = auth.get("auth", {}).get("cookie") or auth.get("cookie")
    if cookie:
        val = (
            next(filter(lambda x: x.find("sess") != -1, cookie.split(";")), "") or ""
        ).replace("sess=", "")
    return fix_val(val)


def get_id(auth):
    val = None
    if auth.get("auth_id"):
        val = re.sub(r"^auth_id=", "", str(auth.get("auth_id")).strip())
    cookie = auth.get("auth", {}).get("cookie") or auth.get("cookie")
    if cookie:
        val = (
            next(filter(lambda x: x.find("auth_id") != -1, cookie.split(";")), "") or ""
        ).replace("auth_id=", "")
    return fix_val(val)


def get_uid(auth):
    val = None
    if auth.get("auth_uid"):
        val = re.sub(r"^auth_uid[^=]*=", "", str(auth.get("auth_uid")).strip())
    elif auth.get("auth_uid_"):
        val = re.sub(r"^auth_uid[^=]*=", "", str(auth.get("auth_uid_")).strip())
    cookie = auth.get("auth", {}).get("cookie") or auth.get("cookie")
    if cookie:
        val = (
            next(filter(lambda x: x.find("auth_uid") != -1, cookie.split(";")), "")
            or ""
        )
        val = val.replace("auth_uid", "")
        val = re.sub("[=_]", "", val)
    return fix_val(val)


def x_bc(auth):
    val = (
        auth.get("x_bc")
        or auth.get("x-bc")
        or auth.get("auth", {}).get("x-bc")
        or auth.get("auth", {}).get("x_bc")
        or ""
    )
    return fix_val(val)


def get_user_agent(auth):
    val = auth.get("user_agent", "") or ""
    return fix_val(val)


def extra_cookies(raw_cookies):
    """Non-core OnlyFans browser cookies, excluding sess/auth_id/auth_uid*."""
    if not isinstance(raw_cookies, dict):
        return {}
    out = {}
    for key, value in raw_cookies.items():
        if not isinstance(key, str):
            continue
        name = fix_val(key)
        if not name or name in {"sess", "auth_id", "auth_uid"} or name.startswith("auth_uid_"):
            continue
        cleaned = fix_val(str(value)) if value is not None else ""
        if cleaned:
            out[name] = cleaned
    return out


def get_cookies(auth):
    """Extra browser cookies stored in auth.json (or parsed from a legacy cookie string)."""
    if not isinstance(auth, dict):
        return {}
    raw = auth.get("cookies")
    if not isinstance(raw, dict):
        raw = auth.get("auth", {}).get("cookies") if isinstance(auth.get("auth"), dict) else None
    out = extra_cookies(raw)
    cookie_str = (
        auth.get("auth", {}).get("cookie")
        if isinstance(auth.get("auth"), dict)
        else None
    ) or auth.get("cookie")
    if isinstance(cookie_str, str) and cookie_str.strip():
        parsed = {}
        for part in cookie_str.split(";"):
            if "=" not in part:
                continue
            name, value = part.split("=", 1)
            parsed[name] = value
        for key, value in extra_cookies(parsed).items():
            out.setdefault(key, value)
    return out


def fix_val(value):
    value = value or ""
    value = value.strip()
    value = re.sub("^ +", "", value)
    value = re.sub(" +$", "", value)
    value = re.sub("\n+", "", value)
    return value
