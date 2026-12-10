"""Valid times, regions and optional IBTrACS tracks for cyclone case studies."""

# Extents are (west, east, south, north), in degrees.
# Track file paths are relative to the project root.
CASES = {
    # 'jenna': {
    #     'name': 'Tropical Cyclone Jenna',
    #     'valid_time': '20260106T1200Z',
    #     'extent': (81, 99, -26, -11),
    #     'track': {
    #         'file': 'get_data/tropical_cyclone/ibtracs_last3years.csv',
    #         'sid': '2026003S09089',
    #     },
    # },

'jenna': {'name': 'Tropical Cyclone Jenna',
           'valid_time': '20260106T1200Z',
           'extent': (80.5, 102.6, -23.5, -2.8),
           'track': {'file': 'get_data/tropical_cyclone/ibtracs_last3years.csv',
                     'sid': '2026003S09089'}},


'koji': {'name': 'Tropical Cyclone Koji',
          'valid_time': '20260110T1200Z',
          'extent': (134.6, 157.2, -25.9, -9.4),
          'track': {'file': 'get_data/tropical_cyclone/ibtracs_last3years.csv',
                    'sid': '2026007S15152'}},


'mitchell': {'name': 'Tropical Cyclone Mitchell',
              'valid_time': '20260207T1200Z',
              'extent': (108.3, 142.3, -33.5, -10.6),
              'track': {'file': 'get_data/tropical_cyclone/ibtracs_last3years.csv',
                        'sid': '2026029S16136'}},

}
