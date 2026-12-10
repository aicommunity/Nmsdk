"""Declared host layouts; quantities never create or enlarge a reservation."""
GIB=1024**3


def training_profile(host):
    if host not in ('Elder','Jump12','M40'):
        raise ValueError('dendr_training_profile_not_admitted')
    local=host!='Elder';m40=host=='M40'
    return dict(worker_host=host,
        base='/media/user/Data/Nmsdk-DendrTimeLearner-2-Work' if m40 else '/home/user/dendr-timelearner2',
        host_root='/media/user/Data/TimeLearnerRefactor' if m40 else '/home/user/timelearner-refactor',
        sdk_id='historical-python-support-20261207-a1' if local else 'elder-console-20261207-a1',
        runtime_id={'Elder':'elder-console-20261207-a1','Jump12':'jump12-console-reuse-20261207-a1',
            'M40':'m40-console-reuse-20261210-a1'}[host],
        runtime_gate={'Elder':None,'Jump12':'jump12-relocated-runtime-gate-20261207-a1',
            'M40':'m40-relocated-runtime-gate-20261210-a1'}[host],
        worker_memory_bytes=24*GIB,worker_disk_bytes=(96 if local else 80)*GIB,
        primary_disk_bytes={'Elder':112,'Jump12':9,'M40':1}[host]*GIB,
        native_memory_bytes=16*GIB,controller_memory_during_native_bytes=8*GIB,
        source_ceiling_bytes=32*GIB,local_floor_bytes={'Elder':16,'Jump12':32,'M40':64}[host]*GIB,
        primary_floor_bytes=64*GIB,executor_local_restoration=local,
        maximum_archive_bytes=({'Jump12':9,'M40':1}[host]*GIB-16*1024**2) if local else None)
