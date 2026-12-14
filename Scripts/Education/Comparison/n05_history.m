function n05_history(dest,selection)
% Run after n05_history.py from a fresh MATLAB session.
sdk=fileparts(fileparts(fileparts(fileparts(mfilename('fullpath')))));
index=fullfile(sdk,'Docs','Audit','Neuron-Models-Comparison','Results','2015','Evolution','Sources.csv');
pairs=readtable(index,'TextType','string');
if nargin<2, selection=1:height(pairs); end
assert(~isfolder(dest)); mkdir(dest);
for i=selection
    row=pairs(i,:);
    row.series_id=500+i;
    folder=fullfile(dest,char(row.pair));
    source=fullfile(sdk,'.lab','n05-blobs',char(row.pair));
    fprintf('PAIR %s %s\n',row.pair,row.revision);
    run_all_experiments(source,folder,'MN_Renshow_system','^A$|^B_50_tol$',0,row,'1e-9');
    export_runs(folder);
end
end
