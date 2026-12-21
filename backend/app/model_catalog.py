"""Small reviewed local catalog. Sizing rules are engineering estimates, not benchmark results."""
CATALOG = [
    {'name': 'qwen3:0.6b', 'title': 'Qwen3 0.6B', 'download_gb': .523, 'cpu_ram_gb': 4, 'free_ram_gb': 2,
     'gpu_vram_gb': 2, 'description': 'Smallest option for basic tasks. Tool-use reliability is more limited.'},
    {'name': 'qwen3:1.7b', 'title': 'Qwen3 1.7B', 'download_gb': 1.4, 'cpu_ram_gb': 8, 'free_ram_gb': 3,
     'gpu_vram_gb': 3, 'description': 'A lightweight starting point for CPU-only laptops.'},
    {'name': 'qwen3:4b', 'title': 'Qwen3 4B', 'download_gb': 2.5, 'cpu_ram_gb': 16, 'free_ram_gb': 6,
     'gpu_vram_gb': 6, 'description': 'A stronger candidate when more memory is available.'},
    {'name': 'qwen3:8b', 'title': 'Qwen3 8B', 'download_gb': 5.2, 'cpu_ram_gb': 24, 'free_ram_gb': 10,
     'gpu_vram_gb': 10, 'description': 'For higher-memory PCs. CPU-only responses may be slow.'},
]
CATALOG_NAMES = {m['name'] for m in CATALOG}

def recommend(hardware):
    ram = hardware.get('ram_total_gb')
    available = hardware.get('ram_available_gb')
    disk = hardware.get('disk_free_gb')
    # Use a single GPU's free memory, never the sum of unrelated adapters.
    gpu_free = max((g.get('free_vram_gb') or 0 for g in hardware.get('gpus', [])), default=0)
    entries, eligible = [], []
    for item in CATALOG:
        reasons = []
        cpu_fit = ram is not None and ram >= item['cpu_ram_gb'] - .5
        gpu_host_min = 15.5 if item['cpu_ram_gb'] >= 24 else 7.5
        gpu_fit = ram is not None and ram >= gpu_host_min and gpu_free >= item['gpu_vram_gb']
        required_free = item['free_ram_gb'] if not gpu_fit else 3
        enough_available = available is not None and available >= required_free
        disk_estimate = round(item['download_gb'] * 2 + 1, 1)
        enough_disk = disk is not None and disk >= disk_estimate
        if ram is None:
            rating = 'unknown'
            reasons.append('Check total and available RAM before choosing this model.')
        elif not (cpu_fit or gpu_fit):
            rating = 'not_advised'
            reasons.append('Above the conservative memory profile for this PC.')
        elif not enough_available:
            rating = 'close_apps'
            reasons.append('Close other applications to free memory before loading this model.')
        else:
            rating = 'candidate'
            reasons.append('Estimated memory fit' + (' using detected free GPU memory; acceleration still needs verification.' if gpu_fit else ' for CPU operation.'))
            if enough_disk:
                eligible.append(item['name'])
        if not enough_disk:
            reasons.append('Check model-drive space: allow approximately ' + str(disk_estimate) + ' GB for download/cache headroom.')
        if item['name'] == 'qwen3:0.6b':
            reasons.append('Basic fallback; do not assume reliable multi-tool performance.')
        entries.append({**item, 'rating': rating, 'reasons': reasons, 'disk_headroom_gb': disk_estimate,
                        'source_url': 'https://ollama.com/library/' + item['name']})
    best = eligible[-1] if eligible else None
    for entry in entries:
        entry['recommended'] = entry['name'] == best
    return {'recommended_model': best, 'catalog': entries,
            'notice': 'Estimates for short-context use, not measured speed or guaranteed compatibility. Actual RAM use exceeds the download size; test the selected model on this PC.'}
