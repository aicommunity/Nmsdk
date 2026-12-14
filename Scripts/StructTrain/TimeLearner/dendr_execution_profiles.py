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


def test_profile(host,frequency):
    """Finite Test/8 historical/one target profile; restoration stays local."""
    if host not in ('Elder','Jump12','M40','Worker4') or frequency not in (2000,20000):
        raise ValueError('dendr_Test_profile_not_admitted')
    if host=='Worker4' and frequency!=2000:
        raise ValueError('dendr_Test_Worker4_20000_not_admitted')
    source=(2 if frequency==2000 else 8)*GIB;m40=host=='M40';worker4=host=='Worker4'
    return dict(worker_host=host,frequency_hz=frequency,
        base='/media/user/Data/Nmsdk-DendrTimeLearner-2-Work' if m40 else '/home/user/dendr-timelearner2',
        host_root='/media/user/Data/TimeLearnerRefactor' if m40 else
            '/home/user/Nmsdk-experiments' if worker4 else '/home/user/timelearner-refactor',
        sdk_id='elder-console-20261207-a1' if host=='Elder' else 'historical-python-support-20261207-a1',
        runtime_id={'Elder':'elder-console-20261207-a1','Jump12':'jump12-console-reuse-20261207-a1',
            'M40':'m40-console-reuse-20261210-a1','Worker4':'worker4-console-reuse-20261210-a1'}[host],
        runtime_gate={'Elder':None,'Jump12':'jump12-relocated-runtime-gate-20261207-a1',
            'M40':'m40-relocated-runtime-gate-20261210-a1','Worker4':'worker4-relocated-runtime-gate-20261210-a1'}[host],
        worker_memory_bytes=(16 if worker4 else 24)*GIB,native_memory_bytes=(6 if worker4 else 8)*GIB,
        worker_disk_bytes=4*source+128*1024**2,source_ceiling_bytes=source,
        primary_disk_bytes=GIB if m40 else source+64*1024**2,
        maximum_archive_bytes=GIB-16*1024**2 if m40 else source+16*1024**2,
        local_floor_bytes={'Elder':16,'Jump12':32,'M40':64,'Worker4':16}[host]*GIB,
        primary_floor_bytes=64*GIB,executor_local_restoration=True)
