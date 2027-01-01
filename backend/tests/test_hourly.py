from typing import Any

import pytest
from conftest import DAY, RUN, make_hours

from sunward.hourly import place_hours, sky
from sunward.models import Sky


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ({"cloud_cover_pct": 19}, Sky.CLEAR),
        ({"cloud_cover_pct": 20}, Sky.PARTLY_CLOUDY),
        ({"cloud_cover_pct": 79}, Sky.PARTLY_CLOUDY),
        ({"cloud_cover_pct": 80}, Sky.CLOUDY),
        ({"weather_code": 45}, Sky.FOG),
        ({"weather_code": 95}, Sky.THUNDERSTORM),
        ({"weather_code": 61, "precipitation_mm": 0.1, "temperature_c": 0}, Sky.RAIN),
        ({"weather_code": 71, "precipitation_mm": 0.1, "temperature_c": 3}, Sky.SNOW),
        # The code names no precipitation although the hour is wet: temperature decides.
        ({"weather_code": 3, "precipitation_mm": 0.1, "temperature_c": 1}, Sky.SNOW),
        ({"weather_code": 3, "precipitation_mm": 0.1, "temperature_c": 2}, Sky.RAIN),
        # The code names precipitation although the hour is dry.
        ({"weather_code": 71, "cloud_cover_pct": 90}, Sky.CLOUDY),
    ],
)
def test_sky_agrees_with_the_amounts(values: dict[str, Any], expected: Sky) -> None:
    dry = {"temperature_c": 5, "cloud_cover_pct": 0, "precipitation_mm": 0.0, "weather_code": 0}
    assert sky(**(dry | values)) is expected


def test_place_hours_join_the_values_of_an_hour() -> None:
    wet = make_hours().model_copy(update={"precipitation_mm": [0.0] * 14 + [1.2] + [0.0] * 9})
    result = place_hours("a", RUN, [wet])
    hours = result.days[DAY]
    assert len(hours) == 24
    assert (hours[14].precipitation_mm, hours[14].sky, hours[14].is_day) == (1.2, Sky.RAIN, True)
    assert (hours[20].sky, hours[20].is_day) == (Sky.CLEAR, False)
