"""Decode explicit calibration proof matrices through the shared observation API.

This checks representation and request binding; scientific auditors still check
all original design, waveform, scoring and calibrated-package constraints.
"""
from .native_evidence import require
from .recording_observations import decode_recorded_observation


def check_matrix_representation(matrix, *, compact):
    fields = {'requests', 'observations'} | ({'kind', 'schema_version'} if compact else set())
    require(type(matrix) is dict and set(matrix) == fields and (not compact or
            matrix['kind'] == 'native_calibration_matrix' and type(matrix['schema_version']) is int and
            matrix['schema_version'] == 2), 'unknown_calibration_proof_matrix')
    require(type(matrix['requests']) is list and type(matrix['observations']) is list and
            len(matrix['observations']) <= len(matrix['requests']) <= 10000,
            'incomplete_calibration_proof_matrix')
    return matrix


def decode_calibration_matrix(matrix, *, proof_source=None):
    require(type(matrix) is dict, 'unknown_calibration_proof_matrix')
    compact = matrix.get('kind') == 'native_calibration_matrix'
    fields = {'requests', 'observations'} | ({'kind', 'schema_version'} if compact else set())
    require(set(matrix) == fields and (not compact or
            type(matrix['schema_version']) is int and matrix['schema_version'] == 2),
            'unknown_calibration_proof_matrix')
    requests, observations = matrix['requests'], matrix['observations']
    require(type(requests) is list and 2 <= len(requests) <= 10000 and
            type(observations) is list and len(observations) == len(requests),
            'incomplete_calibration_proof_matrix')
    if not compact:
        return matrix
    require(proof_source is not None, 'recorded_recognition_proof_source_required')
    wanted = {}
    for request in requests:
        require(type(request) is dict and type(request.get('run_id')) is str and
                type(request.get('trial_id')) is str and 'duration' in request,
                'unknown_calibration_proof_request')
        key = (request['run_id'], request['trial_id'])
        require(key not in wanted, 'duplicate_calibration_proof_request')
        wanted[key] = request
    decoded, seen = [], set()
    for observation in observations:
        require(type(observation) is dict and type(observation.get('run_id')) is str and
                type(observation.get('trial_id')) is str, 'unexpected_calibration_proof_observation')
        key = (observation.get('run_id'), observation.get('trial_id'))
        require(key in wanted and key not in seen, 'unexpected_calibration_proof_observation')
        seen.add(key)
        require(type(observation.get('schema_version')) is int and observation['schema_version'] == 3 and
                type(observation.get('samples_ref')) is dict and
                type(observation['samples_ref'].get('schema_version')) is int and
                observation['samples_ref']['schema_version'] == 2,
                'calibration_proof_requires_content_reference')
        decoded.append(decode_recorded_observation(observation, proof_source=proof_source,
                       request_duration=wanted[key]['duration']))
    return dict(requests=requests, observations=decoded)
