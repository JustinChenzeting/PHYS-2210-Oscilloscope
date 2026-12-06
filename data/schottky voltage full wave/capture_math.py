"""Capture the instrument MATH trace over Ethernet and plot the complete record."""
import argparse
import csv
from datetime import datetime
import importlib.util
import json
from pathlib import Path
import statistics

parser = argparse.ArgumentParser()
parser.add_argument('--folder', required=True)
parser.add_argument('--input-vpp', required=True, type=float)
parser.add_argument('--host', default='169.254.219.124')
args = parser.parse_args()
base = Path(__file__).resolve().parent
out = base / args.folder
out.mkdir(exist_ok=False)
spec = importlib.util.spec_from_file_location('wave_parser', base.parent.parent / 'capture_usb.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
import vxi11
scope = vxi11.Instrument(args.host)
scope.timeout = 15
saved = {}
meta = {'retrieved_at': datetime.now().astimezone().isoformat(), 'host': args.host,
        'transport': 'Ethernet VXI-11', 'nominal_input_vpp': args.input_vpp, 'nominal_input_frequency_hz': 5000,
        'nominal_settings_source': 'User-provided folder label; generator settings not independently verified.',
        'restoration': {}, 'complete': False}
try:
    meta['identity'] = scope.ask('*IDN?').strip()
    meta['math_configuration'] = scope.ask('MATH?').strip()
    meta['waveform_source'] = 'Instrument MATH trace directly; no software channel subtraction'
    for key in ['HEADER', 'DATA:SOURCE', 'DATA:ENCDG', 'DATA:WIDTH', 'DATA:START', 'DATA:STOP']:
        saved[key] = scope.ask(key + '?').strip().rsplit(None, 1)[-1]
    scope.write('HEADER 0')
    meta['acquisition_mode'] = scope.ask('ACQUIRE:MODE?').strip()
    meta['acquisition_state'] = scope.ask('ACQUIRE:STATE?').strip()
    if scope.ask('SELECT:MATH?').strip() != '1':
        raise RuntimeError('MATH must be enabled')
    scope.write('DATA:SOURCE MATH;:DATA:ENCDG ASCII;:DATA:WIDTH 2;:DATA:START 1')
    count = int(scope.ask('WFMOUTPRE:RECORDLENGTH?').strip())
    scope.write(f'DATA:STOP {count}')
    response = scope.ask('WAVFRM?')
    (out / 'MATH_instrument_response.txt').write_text(response + '\n')
    preamble, times, volts, codes = module.parse_waveform(response, allow_hires_env=(
        ',TBS2074B,' in meta['identity'] and 'FV:v1.31.16;' in meta['identity']
        and meta['acquisition_mode'] == 'HIRES'))
    if len(times) != count:
        raise RuntimeError('Incomplete record')
    with (out / 'MATH_waveform.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['time_s', 'voltage_v', 'adc_code'])
        writer.writerows(zip(times, volts, codes))
    meta['preamble'] = preamble
    meta['statistics'] = {'samples': count, 'minimum_v': min(volts), 'maximum_v': max(volts),
                          'peak_to_peak_v': max(volts)-min(volts), 'mean_v': statistics.fmean(volts)}
    meta['complete'] = True
except Exception as exc:
    meta['error'] = str(exc)
    raise
finally:
    for key in [k for k in saved if k != 'HEADER'] + (['HEADER'] if 'HEADER' in saved else []):
        try:
            scope.write(key + ' ' + saved[key])
            actual = scope.ask(key + '?').strip().rsplit(None, 1)[-1]
            meta['restoration'][key] = {'expected': saved[key], 'actual': actual, 'ok': actual == saved[key]}
        except Exception as exc:
            meta['restoration'][key] = {'ok': False, 'error': str(exc)}
    scope.close()
    (out / 'metadata.json').write_text(json.dumps(meta, indent=2) + '\n')
if not all(x['ok'] for x in meta['restoration'].values()):
    raise RuntimeError('Scope settings restoration failed; inspect metadata')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(10, 5), layout='constrained')
ax.plot([t*1000 for t in times], volts, color='#9b287b', linewidth=1)
ax.set(xlabel='Time relative to trigger (ms)', ylabel='Voltage (V)',
       title=f'Schottky full-wave voltage | MATH channel\nNominal input: {args.input_vpp:g} Vpp, 5 kHz',
       xlim=(times[0]*1000, times[-1]*1000))
ax.grid(alpha=0.25)
fig.savefig(out / 'MATH.png', dpi=240)
fig.savefig(out / 'MATH.pdf')
plt.close(fig)
print(json.dumps(meta['statistics']))
print('Saved:', out)

