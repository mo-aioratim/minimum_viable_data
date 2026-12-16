"""Valid times, regions and optional IBTrACS tracks for cyclone case studies."""

# Extents are (west, east, south, north), in degrees.
# Track file paths are relative to the project root.
CASES = {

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

'horacio': {'name': 'Tropical Cyclone Horacio',
             'valid_time': '20260223T1200Z',
             'extent': (59.3, 87.9, -43.3, -6.800000000000001),
             'track': {'file': 'get_data/tropical_cyclone/ibtracs_last3years.csv',
                       'sid': '2026049S12075'}},

'ewetse': {'name': 'Tropical Cyclone Ewetse',
            'valid_time': '20260121T1200Z',
            'extent': (30.4, 49.6, -30.3, -17.7),
            'track': {'file': 'get_data/tropical_cyclone/ibtracs_last3years.csv',
                      'sid': '2026020S25035'}},


}

EXPERIMENTS = {
	'No Observations': 'o-aa864',
	'GPSRO': 'o-aa865',
	'ATMS': 'o-aa866',
	'ATOVS': 'o-aa867',
    'Control': 'o-aa562',
	# 'Sondes': 'o-aa868',
}