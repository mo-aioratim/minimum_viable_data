"""Valid times, regions and optional IBTrACS tracks for cyclone case studies."""

# Extents are (west, east, south, north), in degrees.
# Track file paths are relative to the project root.
CASES = {
    'jenna': {
        'name': 'Tropical Cyclone Jenna',
        'valid_time': '20260106T1200Z',
        'extent': (81, 99, -26, -11),
        'track': {
            'file': 'get_data/tropical_cyclone/ibtracs_last3years.csv',
            'sid': '2026003S09089',
        },
    },
}
