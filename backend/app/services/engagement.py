def compute_engagement_rate(likes: int | None, comments: int | None, views: int | None) -> float | None:
    if not views or views <= 0:
        return None
    return round(((likes or 0) + (comments or 0)) / views * 100, 3)
