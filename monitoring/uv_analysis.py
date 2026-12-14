
def analyze_uv(uv_index):
    uv_index = float(uv_index)

    if not 0 <= uv_index <= 20:
        return {
            "category": "Invalid reading",
            "message": "Check the UV sensor reading.",
            "level": "invalid"
        }

    if uv_index < 3:
        return {
            "category": "Low",
            "message": "UV exposure is relatively low.",
            "level": "low"
        }

    elif uv_index < 6:
        return {
            "category": "Moderate",
            "message": "Sun protection is recommended.",
            "level": "moderate"
        }

    elif uv_index < 8:
        return {
            "category": "High",
            "message": "Reduce prolonged direct sun exposure and use sun protection.",
            "level": "high"
        }

    elif uv_index < 11:
        return {
            "category": "Very High",
            "message": "Minimize direct sun exposure and use strong sun protection.",
            "level": "very_high"
        }

    else:
        return {
            "category": "Extreme",
            "message": "Avoid direct sun exposure where possible and use comprehensive sun protection.",
            "level": "extreme"
        }
