function matched_timing(dest)
% Additional tolerance controls for the previously matched N01/N02 schemes.
assert(~isfolder(dest)); mkdir(dest);
for exponent=[9 11]
    d=fullfile(dest,sprintf('tol%d',exponent));
    run_all_experiments([],d,'(NeuronSizeActivity|PresynapticInhibition|FFCharacteristic|OscillationSystem)\.mdl$',...
        '^A_tol$',0,false,sprintf('1e-%d',exponent));
    export_runs(d);
end
end
