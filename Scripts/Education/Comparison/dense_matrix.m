function dense_matrix(src,dest,withRelay)
if nargin<3, withRelay=false; end
assert(~isfolder(dest));
mkdir(dest);
previous=pwd;
restore=onCleanup(@()cd(previous));
cd(dest);
Simulink.fileGenControl('set','CacheFolder',dest,'CodeGenFolder',dest);
addpath(src);
load_system(fullfile(src,'NeuroModelerLibrary.mdl'));
load_system(fullfile(src,'Experiments','Neuroinfo21Msk','Experiment_for_article.slx'));
[name,blocks]=paper2022('Experiment_for_article');
rows={};
for j=1:numel(blocks)
    b=blocks{j};
    label=regexprep(b,'[\r\n]+',' ');
    if ismember(string(label),["Paper2022/Stimulus","Paper2022/Distal","Paper2022/IaF"])
        firstPort=1;
    elseif strcmp(label,'Paper2022/Zone1') || ~isempty(regexp(label,'^Paper2022/Fig[678]_[^/]+/CSNM LTZone$','once'))
        firstPort=2;
    else
        continue
    end
    ph=get_param(b,'PortHandles');
    for k=firstPort:(firstPort+double(withRelay && firstPort==2))
        key=sprintf('b%05dp%03d',j,k);
        set_param(ph.Outport(k),'DataLogging','on','DataLoggingNameMode','Custom','DataLoggingName',key);
        rows(end+1,:)={key,label,k};
    end
end
writetable(cell2table(rows,'VariableNames',{'key','block','port'}),'ports.csv');
assert(size(rows,1)==38+35*double(withRelay));
assert(str2double(get_param(name,'RelTol'))==1e-3);
for trial=1:2
    in=Simulink.SimulationInput(name);
    in=in.setModelParameter('SignalLogging','on','SignalLoggingName','logsout','ReturnWorkspaceOutputs','on','MaxStep','0.00003125');
    result=sim(in);
    solver=result.SimulationMetadata.ModelInfo.SolverInfo;
    disp(solver);
    for j=1:size(rows,1)
        key=rows{j,1};
        v=result.logsout.getElement(key).Values;
        writematrix([v.Time(:) double(v.Data(:))],sprintf('%d-%s.csv',trial,key));
    end
    fprintf('%s %d %s\n',name,trial,version);
end
close_system(name,0);
end
