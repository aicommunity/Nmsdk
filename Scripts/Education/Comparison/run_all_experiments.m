function run_all_experiments(source, dest)
% Run on a machine with MATLAB + Simulink. Never save a modified source model.
here = fileparts(mfilename('fullpath'));
sdk = fileparts(fileparts(fileparts(here)));
audit = fullfile(sdk,'Docs','Audit','Neuron-Models-Comparison');
if nargin<1, source=fullfile(sdk,'.lab','mat'); end
if nargin<2, dest=fullfile(sdk,'.lab',['simulink-' datestr(now,'yyyymmdd-HHMMSS')]); end
assert(~isfolder(dest),'Output folder already exists');
assert(license('test','Simulink') && isfile(fullfile(source,'NeuroModelerLibrary.mdl')));
assert(isempty(find_system('SearchDepth',0,'Type','block_diagram')), ...
    'Use a fresh MATLAB batch session to avoid modifying loaded models.');
mkdir(dest);
oldPath=path; oldDir=pwd;
cleanup=onCleanup(@() restore_session(oldDir,oldPath));
cd(dest);
copyfile(fullfile(source,'NeuroModelerLibrary.mdl'),dest);
addpath(dest);
versionInfo=ver; save('environment.mat','versionInfo');
files=readtable(fullfile(audit,'MATLAB','Sources.csv'),'TextType','string');
spec=jsondecode(fileread(fullfile(audit,'Experiments','experiments.json')));
failed=0;
for i=1:height(files)
    rel=char(files.model(i));
    if strcmp(rel,'NeuroModelerLibrary.mdl'), continue; end
    folder=fullfile(dest,sprintf('%03d',i)); mkdir(folder);
    fid=fopen(fullfile(folder,'source.txt'),'w');fprintf(fid,'%s\n%s\n',rel,char(files.sha256(i)));fclose(fid);
    copyfile(fullfile(source,rel),folder);
    [~,name,ext]=fileparts(rel);
    try
        cd(folder);
        load_system(fullfile(folder,[name ext]));
        blocks=find_system(name,'LookUnderMasks','none','FollowLinks','off','Type','Block');
        [ports,portMap]=instrument(blocks);
        assert(~isempty(ports),'No available signals');
        writetable(portMap,'ports.csv');
        original.Solver=get_param(name,'Solver');
        original.StartTime=get_param(name,'StartTime');
        original.StopTime=get_param(name,'StopTime');
        original.MaxStep=get_param(name,'MaxStep');
        original.RelTol=get_param(name,'RelTol');
        original.Masks=maskValues(blocks);
        save('original.mat','original');
        modes={'A'};
        if contains(rel,'Neuroinfo21Msk')
            modes={'A','A_fixed','B_ksi','B_average','B_ksi_average','B_subthreshold','B_gain'};
        end
        for mode=modes
            hz=0;
            if ~strcmp(mode{1},'A')
                ix=find(strcmp({spec.batches.group},'Fig5'),1);
                hz=reshape(spec.batches(ix).frequency_hz,1,[]);
            end
            for rate=hz
                for repetition=1:spec.repeat
                    sub=fullfile(folder,sprintf('%s_%d_%d',mode{1},rate,repetition));mkdir(sub);
                    in=Simulink.SimulationInput(name);
                    in=in.setModelParameter('SignalLogging','on','SignalLoggingName','logsout','ReturnWorkspaceOutputs','on');
                    if rate>0
                        in=in.setModelParameter('SolverType','Fixed-step','Solver','ode4','FixedStep',sprintf('%.17g',1/rate));
                    end
                    changes=cell(0,3);
                    for j=1:numel(blocks)
                        b=blocks{j};
                        ref=get_param(b,'ReferenceBlock');
                        if strcmp(mode{1},'B_gain') && any(strcmp(b,{[name '/Gain1'],[name '/Gain2']}))
                            in=in.setBlockParameter(b,'Gain','1');
                            changes(end+1,:)={b,'Gain','1'}; %#ok<AGROW>
                        end
                        if contains(mode{1},'ksi') && endsWith(ref,'CSNM Synapse')
                            in=in.setBlockParameter(b,'UseKsi','on');
                            changes(end+1,:)={b,'UseKsi','on'}; %#ok<AGROW>
                        end
                        if contains(mode{1},'average') && endsWith(ref,'CSNM LTZone')
                            % Count the actual compartment outputs driving this generator.
                            ph=get_param(b,'PortHandles');
                            count=0;
                            for port=ph.Inport(:)'
                                line=get_param(port,'Line');
                                if line==-1, continue; end
                                owner=get_param(line,'SrcBlockHandle');
                                if owner==-1, continue; end
                                if strcmp(get_param(owner,'BlockType'),'Sum')
                                    pp=get_param(owner,'PortHandles');
                                    count=count+numel(pp.Inport);
                                end
                            end
                            if count>2 && mod(count,2)==0
                                in=in.setBlockParameter(b,'NM',num2str(count/2));
                                changes(end+1,:)={b,'NM',num2str(count/2)}; %#ok<AGROW>
                            end
                        end
                    end
                    if strcmp(mode{1},'B_subthreshold')
                        % Existing 1- and 2-segment groups only. No synthetic Ns=3/4.
                        for j=1:numel(blocks)
                            b=blocks{j};
                            if endsWith(get_param(b,'ReferenceBlock'),'CSNM LTZone') && ...
                               ~isempty(regexp(b,'/CSNM[12]x[0-3]/','once'))
                                in=in.setBlockParameter(b,'T','10');
                                changes(end+1,:)={b,'T','10'}; %#ok<AGROW>
                            end
                        end
                    end
                    if startsWith(mode{1},'B_'), assert(~isempty(changes),'No original masks matched the requested treatment.'); end
                    in=in.setPostSimFcn(@(result) capture(result,blocks,name));
                    result=sim(in);
                    save(fullfile(sub,'run.mat'),'result','changes','rate','mode','repetition','-v7.3');
                    logs=result.logsout;
                    assert(logs.numElements>0,'Missing signal log');
                    for k=1:logs.numElements
                        e=logs.getElement(k);
                        v=e.Values;
                        if ~isa(v,'timeseries'), continue; end % buses remain in run.mat
                        t=v.Time(:); y=v.Data;
                        if ~v.IsTimeFirst, y=permute(y,[ndims(y) 1:ndims(y)-1]); end
                        writematrix([t reshape(y,numel(t),[])],fullfile(sub,sprintf('%s.csv',e.Name)));
                    end
                end
            end
        end
    catch err
        failed=failed+1;
        fid=fopen(fullfile(folder,'FAILED.txt'),'w');fprintf(fid,'%s',getReport(err,'extended','hyperlinks','off'));fclose(fid);
    end
    if bdIsLoaded(name), close_system(name,0); end
    cd(dest);
end
assert(failed==0,'%d models failed. Inspect FAILED.txt.',failed);
end
function [ports,map]=instrument(blocks)
ports=[]; rows=cell(0,3);
for j=1:numel(blocks)
    b=blocks{j}; ph=get_param(b,'PortHandles');
    for k=1:numel(ph.Outport)
        p=ph.Outport(k);
        if get_param(p,'Line')==-1, continue; end
        key=sprintf('b%05dp%03d',j,k);
        set_param(p,'DataLogging','on','DataLoggingNameMode','Custom','DataLoggingName',key);
        ports(end+1)=p;rows(end+1,:)={key,b,k}; %#ok<AGROW>
    end
end
map=cell2table(rows,'VariableNames',{'key','block','port'});
end
function masks=maskValues(blocks)
masks=cell(0,4);
for j=1:numel(blocks)
    b=blocks{j}; keys=get_param(b,'MaskNames');
    for k=1:numel(keys)
        expr=get_param(b,keys{k});
        try, value=slResolve(expr,b); catch, value=expr; end
        masks(end+1,:)={b,keys{k},expr,value}; %#ok<AGROW>
    end
end
end
function result=capture(~,blocks,name)
result=struct();
result.solverSettings=struct('Solver',get_param(name,'Solver'),'FixedStep',get_param(name,'FixedStep'),'RelTol',get_param(name,'RelTol'));
result.effectiveMasks=maskValues(blocks);
end
function restore_session(oldDir,oldPath)
bdclose('all');cd(oldDir);path(oldPath);
end
