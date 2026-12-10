"""Internationalization (i18n) catalog for error messages and accessibility labels."""

from __future__ import annotations

AR = {
    "auth": {
        "register_success": "Account created successfully",
        "login_success": "Logged in successfully",
        "invalid_email": "Invalid email address",
        "password_too_short": "Password must be at least 6 characters",
        "email_taken": "An account with this email already exists",
        "demo_login_disabled": "Demo login disabled in production",
        "not_authenticated": "Not authenticated",
        "admin_required": "Admin privileges required",
    },
    "accessibility": {
        "wcag_compliant": "WCAG 2.1 AA compliant",
        "skip_link": "Skip to main content",
        "aria_label_prefix": "KhojAI",
    },
}

EN = {
    "auth": {
        "register_success": "Account created successfully",
        "login_success": "Logged in successfully",
        "invalid_email": "Please enter a valid email address",
        "password_too_short": "Password must be at least 6 characters",
        "email_taken": "An account with this email already exists. Please sign in.",
        "invalid_credentials": "Invalid email or password",
        "demo_login_disabled": "Demo login disabled in production",
        "not_authenticated": "Not authenticated",
        "admin_required": "Admin privileges required",
    },
    "accessibility": {
        "wcag_compliant": "WCAG 2.1 AA compliant",
        "skip_link": "Skip to main content",
        "aria_label_prefix": "KhojAI",
    },
}

DEFAULT_LANG = "EN"


def t(key: str, lang: str = DEFAULT_LANG) -> str:
    """Translate a message key for the given language."""
    catalog = AR if lang.startswith("AR") or lang == "ar" else EN
    keys = key.split(".")
    value = catalog
    for k in keys:
        if isinstance(value, dict) and k in value:
            value = value[k]
        else:
            return f"[[missing:{key}]]"
    return str(value)


def accessibility_label(key: str, **kwargs) -> str:
    """Generate an accessibility label with optional i18n substitution."""
    base = ACCESSIBILITY_KEYS.get(key, key)
    if kwargs:
        return base.format(**kwargs)
    return base


ACCESSIBILITY_KEYS = {
    "skip_nav": "Skip navigation",
    "main_content": "Main content",
    "search_button": "Search",
    "menu_button": "Open menu",
    "close_button": "Close menu",
    "logout_button": "Log out",
    "login_button": "Log in",
    "register_button": "Register",
    "upload_button": "Upload file",
    "file_input": "Select file",
    "user_role": "User role: {role}",
}


def set_language(lang: str) -> None:
    """Set the default language for translations."""
    global DEFAULT_LANG
    DEFAULT_LANG = lang


def get_language() -> str:
    """Get the current default language."""
    return DEFAULT_LANG
