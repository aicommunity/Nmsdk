function multistate_batch(dest)
% Preserve the layout used by multistate_results.py. No source model is saved.
assert(~isfolder(dest)); mkdir(dest);
for batch={'ms01MS','ms01MS_grid','ms02MS_orig','ms03reset','ms03loop'}
    d=fullfile(dest,batch{1});
    switch batch{1}
        case 'ms03reset'
            run_all_experiments([],d,'PotentialDependentChannels','^Reset_',0,false,'1e-9');
        otherwise
            modes=struct('ms01MS','MS_tol','ms01MS_grid','MS_grid_tol',...
                         'ms02MS_orig','MS_orig','ms03loop','MS_loop_tol');
            run_all_experiments([],d,'N03 ',['^' modes.(batch{1}) '$'],0,false,'1e-9');
    end
    export_runs(d);
end
end
