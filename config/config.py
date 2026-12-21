from pathlib import Path


ctrl_id = 'o-aa562'

experiments = {
	'No Observations': 'o-aa864',
	'GPSRO': 'o-aa865',
	'ATMS': 'o-aa866',
	'ATOVS': 'o-aa867',
	'Sondes': 'o-aa868',
}

dashboard_experiments = {
	'No Observations': 'o-aa864',
	'GPSRO': 'o-aa865',
	'ATMS': 'o-aa866',
	'ATOVS': 'o-aa867',
	'Sondes': 'o-aa868',
	# 'Comparison (RMSE)': 'comparison',
}

data_dir = Path('/data/scratch/a.ioratimuba/mvd_experiments')
sample_id = 'atmos_sample_01'
project_dir = Path(__file__).resolve().parent.parent
plot_root = project_dir / 'outputs'
