def validate(results, expected_count):
    job_status='COMPLETED'
    delivery_status='AVAILABLE'
    job_uuid='fixture'
    if delivery_status != 'AVAILABLE':
        raise RuntimeError(f'AI Core job {job_uuid} has invalid delivery state {delivery_status!r}. Cannot accept or confirm expired/acknowledged delivery.')
    if job_status != 'COMPLETED':
        raise RuntimeError(f'AI Core job {job_uuid} has unexpected status {job_status!r}; expected COMPLETED. Aborting to avoid confirming a bad delivery.')
    if not results:
        raise RuntimeError(f'AI Core returned 0 results for job {job_uuid} (job status={job_status!r}). Cannot mark album COMPLETED with empty photo list.')
    if type(expected_count) is not int or not 1 <= expected_count <= 10 or len(results) != expected_count:
        raise RuntimeError(f'AI Core returned {len(results)} photos, but {expected_count} were expected for job {job_uuid}. Aborting invalid delivery count.')
    if len(results) > 10 or any((not isinstance(item.get('order_index'), int) or not 0 <= item['order_index'] < 10 for item in results)):
        raise ValueError('Invalid result count or order_index')
    if len({item['order_index'] for item in results}) != len(results):
        raise ValueError('Duplicate result order_index')
    return True
