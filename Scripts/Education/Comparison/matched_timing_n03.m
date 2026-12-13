function matched_timing_n03(dest)
% Match the three N03 periods at fixed MaxStep and two stricter tolerances.
assert(~isfolder(dest)); mkdir(dest);
for exponent=[9 11]
    d=fullfile(dest,sprintf('tol%d',exponent));
    run_all_experiments([],d,'PulseNeuronMembraneCapacityTest\.mdl$',...
        '^(A|B_T150|B_T600)_tol$',0,false,sprintf('1e-%d',exponent));
    export_runs(d);
end
end
