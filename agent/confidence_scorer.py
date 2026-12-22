def score(data: dict, pages: list[dict]) -> float:
    overview = 1.0 if len([s for s in data.get("overview", "").split(".") if s.strip()]) == 2 else 0.0
    icp = min(len(data.get("target_audience", [])) / 2, 1)
    contacts = min((len(data.get("contact_emails", [])) + len(data.get("phone_numbers", []))) / 2, 1)
    if data.get("entity_type") == "individual":
        leadership = min(len(data.get("linkedin_profiles", [])), 1)
    else:
        leadership = min(len(data.get("leadership", [])) / 2, 1)
    first_party_count = sum(1 for page in pages if not page.get("external", False))
    source_quality = min(first_party_count / 3, 1)
    return round(.25*overview + .20*icp + .20*contacts + .20*leadership + .15*source_quality, 2)
