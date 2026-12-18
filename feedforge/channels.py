"""Channel and funnel presets: sizes/formats per publishing destination."""

CHANNEL_PRESETS = {
    "meta": {"name": "Meta", "sizes": [(1080, 1080), (1200, 628), (1080, 1920)],
             "format": "png", "aspect": "1:1"},
    "tiktok": {"name": "TikTok", "sizes": [(1080, 1920), (1080, 1080)],
               "format": "png", "aspect": "9:16"},
    "pinterest": {"name": "Pinterest", "sizes": [(1000, 1500), (1080, 1080)],
                  "format": "png", "aspect": "2:3"},
    "snapchat": {"name": "Snapchat", "sizes": [(1080, 1920)],
                 "format": "png", "aspect": "9:16"},
    "reddit": {"name": "Reddit", "sizes": [(1200, 628), (1080, 1080)],
               "format": "jpg", "aspect": "1.91:1"},
    "chatgpt": {"name": "ChatGPT", "sizes": [(1080, 1080), (1200, 628)],
                "format": "png", "aspect": "1:1"},
    "bing": {"name": "Bing Ads", "sizes": [(1200, 628), (1080, 1080)],
             "format": "jpg", "aspect": "1.91:1"},
    "klaviyo": {"name": "Klaviyo", "sizes": [(1200, 1200), (1080, 1080)],
                "format": "png", "aspect": "1:1"},
    "email": {"name": "Email", "sizes": [(1200, 628), (600, 600)],
              "format": "jpg", "aspect": "1.91:1"},
}

FUNNEL_PRESETS = {
    "ppc": {"name": "PPC", "channels": ["bing", "chatgpt"],
            "sizes": [(1200, 628), (1080, 1080)]},
    "paid_social": {"name": "Paid Social",
                    "channels": ["meta", "tiktok", "pinterest", "snapchat", "reddit"],
                    "sizes": [(1080, 1080), (1080, 1920), (1200, 628)]},
    "retargeting": {"name": "Retargeting", "channels": ["meta", "tiktok", "reddit"],
                    "sizes": [(1080, 1080), (1200, 628)]},
    "email": {"name": "Email", "channels": ["email", "klaviyo"],
              "sizes": [(1200, 628), (1200, 1200)]},
    "retention": {"name": "Retention", "channels": ["email", "klaviyo", "meta"],
                  "sizes": [(1200, 1200), (1080, 1080)]},
}


def preset_for(channel):
    """Return the preset dict for a channel name (case-insensitive).

    Raises KeyError for an unknown channel.
    """
    key = (channel or "").lower()
    if key not in CHANNEL_PRESETS:
        raise KeyError(f"Unknown channel: {channel!r}. "
                       f"Available: {sorted(CHANNEL_PRESETS)}")
    return CHANNEL_PRESETS[key]


def sizes_for(channel):
    """Return the list of (width, height) sizes for a channel."""
    return list(preset_for(channel)["sizes"])
