function table2022(src,dest,design)
% Two versions of the same network with a common clock, input and solver.
cfg=jsondecode(fileread(design));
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
ports={}; masks={};
synapses={[name '/Synapse']};
for j=1:numel(blocks)
    b=blocks{j};
    label=regexprep(b,'[\r\n]+',' ');
    if ismember(string(label),["Paper2022/Stimulus","Paper2022/Distal","Paper2022/IaF","Paper2022/Synapse"])
        firstPort=1;
    elseif ismember(string(label),["Paper2022/Zone1","Paper2022/Zone2"])
        firstPort=2;
    elseif ~isempty(regexp(label,'^Paper2022/Fig[678]_[^/]+/CSNM LTZone$','once'))
        firstPort=2;
        cell=get_param(b,'Parent');
        parts=find_system(cell,'SearchDepth',1,'LookUnderMasks','all','FollowLinks','on','Type','Block');
        [~,idx]=ismember('UseKsi',get_param([name '/Synapse'],'MaskNames'));
        assert(idx>0);
        found=0;
        for i=1:numel(parts)
            if ismember('UseKsi',get_param(parts{i},'MaskNames'))
                synapses{end+1}=parts{i}; %#ok<AGROW>
                found=found+1;
            end
        end
        assert(found>0,'Missing synapses in %s',cell);
    else
        continue
    end
    ph=get_param(b,'PortHandles');
    for k=firstPort:(firstPort+double(firstPort==2))
        key=sprintf('b%05dp%03d',j,k);
        set_param(ph.Outport(k),'DataLogging','on','DataLoggingNameMode','Custom','DataLoggingName',key);
        ports(end+1,:)={key,label,k}; %#ok<AGROW>
    end
end
assert(size(ports,1)==76 && numel(unique(synapses))==numel(synapses));
writetable(cell2table(ports,'VariableNames',{'key','block','port'}),'ports.csv');
assert(str2double(get_param([name '/Gain1'],'Gain'))==cfg.gains(1));
assert(str2double(get_param([name '/Gain2'],'Gain'))==cfg.gains(2));
meta={};
for mode={'off','on'}
    flag=mode{1};
    for j=1:numel(synapses)
        b=synapses{j};
        assert(str2double(get_param(b,'ksi'))==cfg.ksi);
        if strcmp(flag,'on'), set_param(b,'UseKsi','on'); end
        assert(strcmp(get_param(b,'UseKsi'),flag),'Unexpected UseKsi at %s',b);
        masks(end+1,:)={flag,regexprep(b,'[\r\n]+',' '),get_param(b,'UseKsi'),get_param(b,'ksi')}; %#ok<AGROW>
    end
    for trial=1:cfg.repeat
        in=Simulink.SimulationInput(name);
        in=in.setModelParameter('SignalLogging','on','SignalLoggingName','logsout','ReturnWorkspaceOutputs','on',...
            'MaxStep',num2str(cfg.matlab_max_step_s,17),'RelTol',num2str(cfg.relative_tolerance,17));
        result=sim(in);
        solver=result.SimulationMetadata.ModelInfo.SolverInfo;
        disp(solver);
        vsl=ver('simulink');
        meta(end+1,:)={flag,trial,version,vsl.Version,get_param(name,'Solver'),...
            cfg.matlab_max_step_s,cfg.relative_tolerance}; %#ok<AGROW>
        for j=1:size(ports,1)
            key=ports{j,1};
            v=result.logsout.getElement(key).Values;
            fid=fopen(sprintf('%s-%d-%s.csv',flag,trial,key),'w');
            assert(fid>=0);
            fprintf(fid,'%.17g,%.17g\n',[v.Time(:) double(v.Data(:))]');
            fclose(fid);
        end
        fprintf('Table2022 %s %d\n',flag,trial);
    end
end
writetable(cell2table(masks,'VariableNames',{'profile','block','UseKsi','ksi'}),'masks.csv');
writetable(cell2table(meta,'VariableNames',{'profile','trial','matlab','simulink','solver','max_step_s','rel_tol'}),'solver.csv');
close_system(name,0);
end
