function iaf_pair(snapshot,dest,maxStep,skipFirst)
if nargin<4, skipFirst=false; end
validateattributes(skipFirst,{'logical'},{'scalar'});
if nargin<3, maxStep=0.001; end
validateattributes(maxStep,{'double'},{'scalar','positive','finite'});
% Run in a new MATLAB batch session on an isolated copy.
assert(~isfolder(dest)); mkdir(dest);
cd(dest); addpath(snapshot);
load_system(fullfile(snapshot,'NeuroModelerLibrary.mdl'));
assert(bdIsLoaded('NeuroModelerLibrary'));
load_system(fullfile(snapshot,'Experiments','Neuroinfo21Msk','Experiment_for_article.slx'));
name=paper2022('Experiment_for_article');
set_param([name '/Stimulus'],'Period','200');
signals={'Stimulus','IaF'};
if nargin>=4
    signals{end+1}='Synapse';
end
if skipFirst
    set_param([name '/Stimulus'],'PhaseDelay','300');
end
set_param(name,'StopTime','0.4','Solver','ode45','MaxStep',sprintf('%.17g',maxStep));
for b=signals
    key=b{1};
    add_block('simulink/Sinks/To Workspace',[name '/Record' key], ...
        'VariableName',['record' key],'SaveFormat','Timeseries','MaxDataPoints','inf');
    add_line(name,[key '/1'],['Record' key '/1'],'autorouting','on');
end
fid=fopen('settings.txt','wt');
fprintf(fid,'%s\n',version);
for k={'Solver','RelTol','MaxStep','StopTime'}
    fprintf(fid,'%s=%s\n',k{1},get_param(name,k{1}));
end
for k={'SampleTime','Period','PulseWidth','PhaseDelay','Amplitude'}
    fprintf(fid,'%s=%s\n',k{1},get_param([name '/Stimulus'],k{1}));
end
fclose(fid);
for j=1:2
    result=sim(name,'ReturnWorkspaceOutputs','on');
    for b=signals
        key=b{1};
        ts=result.get(['record' key]);
        a=[ts.Time(:),ts.Data(:)];
        assert(all(isfinite(a),'all'));
        fid=fopen(sprintf('%s-%d.csv',key,j),'wt');
        fprintf(fid,'%.17g,%.17g\n',a'); fclose(fid);
    end
end
close_system(name,0);
end
