function neu12_batch(dest)
% After running the direct afferent series and generating NEU12.json.
for level=[25 50 100]
    for hz=[8000 16000 32000]
        mode=sprintf('Grid_%03d_%d_tol',level,hz);
        d=fullfile(dest,mode);
        run_all_experiments([],d,'N03 ',['^' mode '$'],0,false,'1e-9');
        export_runs(d);
    end
end
end
