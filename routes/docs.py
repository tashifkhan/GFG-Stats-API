"""Docs page settings for the GeeksforGeeks service.

Only values that differ per service belong here. Rendering and routes live in
``routes/docs_shared.py``, which is byte-identical in every stats API repository.
"""

from core.cache_control import BROWSER_MAX_AGE_SECONDS, CDN_MAX_AGE_SECONDS
from core.config import cache_rate_limit_settings as limits
from routes.docs_shared import (
    Endpoint,
    Limits,
    Param,
    Site,
    build_docs_router,
    heatmap_params,
    svg_params,
)
from services.stats_svg import SVG_CACHE_SECONDS

# Real responses from 26 December 2026, with long lists cut short.
EXAMPLES = {
    "/{username}": {
        "status": "success",
        "message": "retrieved",
        "platform": "gfg",
        "username": "striver",
        "cached": False,
        "data": {
            "totalSolved": 256,
            "totalActiveDays": 131,
            "totalContests": 0,
            "currentRating": None,
            "maxRating": None,
            "rank": None,
            "badgesCount": 0,
        },
    },
    "/{username}/profile": {
        "status": "success",
        "message": "retrieved",
        "platform": "gfg",
        "username": "geeksforgeeks",
        "cached": False,
        "data": {
            "displayName": "GeeksforGeeks",
            "username": "geeksforgeeks",
            "avatar": "https://media.geeksforgeeks.org/auth/profile/2b96vg7vtquzvttwyzpj",
            "country": None,
            "countryFlag": None,
            "institution": "Indian Institute of Technology Kharagpur (IIT Kharagpur)",
            "company": None,
            "bio": None,
            "websites": [],
            "social": {"github": None, "twitter": None, "linkedin": None},
            "verified": False,
        },
    },
    "/{username}/stats": {
        "status": "success",
        "message": "retrieved",
        "platform": "gfg",
        "username": "striver",
        "cached": False,
        "data": {
            "totalSolved": 256,
            "totalQuestions": None,
            "acceptanceRate": None,
            "byDifficulty": {"school": 0, "basic": 46, "easy": 86, "medium": 109, "hard": 15},
            "topicAnalysis": [],
        },
    },
    "/{username}/topics": {
        "status": "success",
        "message": "retrieved",
        "platform": "gfg",
        "username": "striver",
        "cached": False,
        "data": [],
    },
    "/{username}/heatmap": {
        "status": "success",
        "message": "retrieved",
        "platform": "gfg",
        "username": "striver",
        "cached": False,
        "data": {
            "totalSubmissions": 256,
            "totalActiveDays": 131,
            "currentStreak": 0,
            "longestStreak": 4,
            "maxDailySubmissions": 8,
            "firstActiveDate": "2017-11-02",
            "lastActiveDate": "2025-11-20",
            "dailyContributions": [{"date": "2017-11-02", "count": 1, "level": 1}],
            "yearlyContributions": [{"year": 2017, "totalSubmissions": 5, "activeDays": 5}],
            "availableYears": [2026, 2025, 2024],
            "view": "all",
            "year": None,
            "startDate": "2017-11-02",
            "endDate": "2025-11-20",
        },
    },
    "/{username}/contests": {
        "status": "success",
        "message": "retrieved",
        "platform": "gfg",
        "username": "striver",
        "cached": False,
        "data": {
            "count": 0,
            "rating": None,
            "maxRating": None,
            "rank": None,
            "globalRanking": None,
            "topPercentage": None,
            "history": [],
        },
    },
    "/{username}/rating": {
        "status": "success",
        "message": "retrieved",
        "platform": "gfg",
        "username": "striver",
        "cached": False,
        "data": {"current": None, "max": None, "history": []},
    },
    "/{username}/badges": {
        "status": "success",
        "message": "retrieved",
        "platform": "gfg",
        "username": "striver",
        "cached": False,
        "data": {"count": 0, "active": None, "list": []},
    },
}

SITE = Site(
    key="gfg",
    name="GeeksforGeeks",
    accent="#2f8d46",
    origin="https://gfg-stats.tashif.codes",
    repo="tashifkhan/GFG-Stats-API",
    param="username",
    handle="username",
    sample="striver",
    title="GeeksforGeeks Stats API: solved problems and heatmaps",
    description=(
        "Free REST API for public GeeksforGeeks (GFG) profiles. Get solved problems by difficulty and "
        "a daily heatmap as JSON, or an SVG stats card for a README."
    ),
    lede=(
        "Look up any public GeeksforGeeks (GFG) profile over REST. You get solved problems by "
        "difficulty, from school to hard, and a heatmap of the days they were solved."
    ),
    about=(
        "GeeksforGeeks has no public API for profiles, so this service reads the practice data behind "
        "the public profile page and returns it as JSON."
    ),
    quickstart="/{username}/stats",
    platform_owner="GeeksforGeeks",
    card_shows="the total solved count and a bar for each difficulty",
    exclude_what="topics",
    examples_date="26 December 2026",
    limits=Limits(
        ip_requests=limits.rate_limit_ip_requests,
        handle_requests=limits.rate_limit_handle_requests,
        window_seconds=limits.rate_limit_window_seconds,
        unknown_ttl=limits.invalid_user_cache_ttl_seconds,
        unknown_ip_requests=limits.invalid_rate_limit_ip_requests,
        unknown_handle_requests=limits.invalid_rate_limit_handle_requests,
        unknown_window_seconds=limits.invalid_rate_limit_window_seconds,
        backoff_base=limits.rate_limit_backoff_base_seconds,
        backoff_max=limits.rate_limit_backoff_max_seconds,
        store_ttl=limits.cache_ttl_seconds,
        svg_store_ttl=SVG_CACHE_SECONDS,
        browser_ttl=BROWSER_MAX_AGE_SECONDS,
        cdn_ttl=CDN_MAX_AGE_SECONDS,
    ),
    legacy_fields=True,
    limits_note=(
        "When Redis is reached only through Upstash's REST API, rate limits also need "
        "`RATE_LIMIT_ENABLED=true`."
    ),
    endpoints=(
        Endpoint(
            "/{username}",
            "Summary",
            (
                "Solved count and active days in one response. Contest, rating and badge fields are "
                "empty for this platform."
            ),
            example=EXAMPLES["/{username}"],
        ),
        Endpoint(
            "/{username}/profile",
            "Profile",
            "Display name, avatar and institution.",
            example=EXAMPLES["/{username}/profile"],
        ),
        Endpoint(
            "/{username}/stats",
            "Solved problems",
            "Problems solved in total and by school, basic, easy, medium and hard.",
            example=EXAMPLES["/{username}/stats"],
        ),
        Endpoint(
            "/{username}/stats/svg",
            "SVG stats card",
            "The solved counts drawn as an image for a README.",
            query=svg_params("topics"),
        ),
        Endpoint(
            "/{username}/topics",
            "Topic counts",
            (
                "Solved problems per topic, when GeeksforGeeks returns topics for the profile. "
                "Otherwise an empty list."
            ),
            example=EXAMPLES["/{username}/topics"],
        ),
        Endpoint(
            "/{username}/heatmap",
            "Solved problem heatmap",
            (
                "Problems solved per day with a level from 0 to 4, streaks, active days and yearly "
                "totals."
            ),
            query=(
                *heatmap_params(2000, 2100),
                Param(
                    "range",
                    "string",
                    "Deprecated name for `view`. It wins when both are set, and it also accepts `last365days`.",
                    playground=False,
                ),
                Param(
                    "month",
                    "integer",
                    "Deprecated. The API checks the range and then ignores the value.",
                    minimum=1,
                    maximum=12,
                    playground=False,
                ),
            ),
            example=EXAMPLES["/{username}/heatmap"],
        ),
        Endpoint(
            "/{username}/contests",
            "Contests",
            (
                "Always empty for GeeksforGeeks. The path exists so one client can call the same "
                "routes on every platform."
            ),
            example=EXAMPLES["/{username}/contests"],
        ),
        Endpoint(
            "/{username}/rating",
            "Rating",
            (
                "Always empty for GeeksforGeeks. The path exists so one client can call the same "
                "routes on every platform."
            ),
            example=EXAMPLES["/{username}/rating"],
        ),
        Endpoint(
            "/{username}/badges",
            "Badges",
            (
                "Always empty for GeeksforGeeks. The path exists so one client can call the same "
                "routes on every platform."
            ),
            example=EXAMPLES["/{username}/badges"],
        ),
    ),
    legacy=(
        Endpoint(
            "/{username}/solved-problems",
            "Solved problem list",
            "The solved problems grouped by difficulty, with a link to each question.",
        ),
    ),
)

router = build_docs_router(SITE)
docs_router = router
