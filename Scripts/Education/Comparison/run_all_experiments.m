function run_all_experiments(source, dest, selectModel, selectMode, selectRates)
% Run on a machine with MATLAB + Simulink. Never save a modified source model.
here = fileparts(mfilename('fullpath'));
sdk = fileparts(fileparts(fileparts(here)));
audit = fullfile(sdk,'Docs','Audit','Neuron-Models-Comparison');
if nargin==0
    % Complete reproducible campaign. Keep every solver series in its own
    % folder, reloading the library before each group of schemes.
    base=fullfile(sdk,'.lab',['simulink-' datestr(now,'yyyymmdd-HHMMSS')]);
    assert(~isfolder(base)); mkdir(base);
    run_all_experiments([],fullfile(base,'baseline1'),'^(N01 |N02 |N03 |N05 |NP01 |N08 |N2021 )','^A$',0);
    run_all_experiments([],fullfile(base,'primary1'),'Neuroinfo(21|25)Msk','^A$',0);
    run_all_experiments([],fullfile(base,'fixed1'),'Neuroinfo21Msk','^A_fixed$',[2000 4000 8000]);
    run_all_experiments([],fullfile(base,'paper2'),'Neuroinfo21Msk','^B_matrix$',[0 2000 4000 8000 16000 32000]);
    run_all_experiments([],fullfile(base,'legacy1'),'N02 .*/MultiSizeCells.mdl|N03 |MN_Renshow_system','^B_D[0-3]$|^B_T(150|600)$|^B_20_open$|^B_50$|^B_50_open$',0);
    run_all_experiments([],fullfile(base,'n02tol'),'N02 .*/(FFCharacteristic|LongDendriteCells)','^A_tol$',0);
    run_all_experiments([],fullfile(base,'n03tol'),'N03 ','_tol$',0);
    export_runs(fullfile(base,'n03tol'));
    export_runs(fullfile(base,'n02tol'));
    export_runs(fullfile(base,'baseline1'),fullfile(base,'primary1'),fullfile(base,'fixed1'),fullfile(base,'paper2'),fullfile(base,'legacy1'));
    return
end
if isempty(source), source=fullfile(sdk,'.lab','NeuroMatlab'); end
if nargin<3, selectModel='.*'; end
if nargin<4, selectMode='.*'; end
if nargin<5, selectRates=[]; end
if nargin<2 || isempty(dest), dest=fullfile(sdk,'.lab',['simulink-' datestr(now,'yyyymmdd-HHMMSS')]); end
assert(~isfolder(dest),'Output folder already exists');
assert(license('test','Simulink') && isfile(fullfile(source,'NeuroModelerLibrary.mdl')));
assert(isempty(find_system('SearchDepth',0,'Type','block_diagram')), ...
    'Use a fresh MATLAB batch session to avoid modifying loaded models.');
[ok,srcInfo]=fileattrib(source); assert(ok); source=srcInfo.Name;
mkdir(dest);
[ok,dstInfo]=fileattrib(dest); assert(ok); dest=dstInfo.Name;
oldPath=path; oldDir=pwd;
cleanup=onCleanup(@() restore_session(oldDir,oldPath));
cd(dest);
% Keep directory layout and all adjacent dependencies from the complete clone.
snapshot=fullfile(dest,'NeuroMatlab');
mkdir(snapshot);
items=dir(source);
for j=1:numel(items)
    label=items(j).name;
    if any(strcmp(label,{'.','..','.git'})), continue; end
    copyfile(fullfile(source,label),fullfile(snapshot,label));
end
addpath(snapshot);
library=fullfile(snapshot,'NeuroModelerLibrary.mdl');
load_system(library);
assert(bdIsLoaded('NeuroModelerLibrary'));
fprintf('LIBRARY %s\n',get_param('NeuroModelerLibrary','FileName'));
versionInfo=ver; save('environment.mat','versionInfo');
files=readtable(fullfile(audit,'MATLAB','Sources.csv'),'TextType','string');
spec=jsondecode(fileread(fullfile(audit,'Experiments','experiments.json')));
failed=0;
for i=1:height(files)
    rel=char(files.model(i));
    if strcmp(rel,'NeuroModelerLibrary.mdl') || isempty(regexp(rel,selectModel,'once')), continue; end
    derived=strcmp(selectMode,'^B_matrix$') && contains(rel,'Neuroinfo21Msk');
    if strcmp(selectMode,'^B_matrix$') && ~derived, continue; end
    folder=fullfile(dest,sprintf('%03d',i+100*derived)); mkdir(folder);
    fid=fopen(fullfile(folder,'source.txt'),'w');fprintf(fid,'%s\n%s\n',rel,char(files.sha256(i)));fclose(fid);
    [subpath,name,~]=fileparts(rel);
    loaded=name;
    try
        cd(fullfile(snapshot,subpath));
        if ~bdIsLoaded('NeuroModelerLibrary'), load_system(library); end
        fprintf('MODEL %d %s\n',i,rel);
        load_system(fullfile(snapshot,rel));
        cd(folder);
        blocks=find_system(name,'LookUnderMasks','none','FollowLinks','off','Type','Block');
        edits=cell(0,3);
        if derived
            [name,blocks,edits]=paper2022(loaded);
        end
        [ports,portMap]=instrument(blocks);
        assert(~isempty(ports),'No available signals');
        writetable(portMap,'ports.csv');
        if ~derived && contains(rel,'Neuroinfo21Msk')
            % find_system skips a few masked compartments. Include these
            % direct children when applying treatments, retaining port IDs.
            for n=1:2
                for d=0:3
                    unit=sprintf('%s/CSNM%dx%d',name,n,d);
                    inside=find_system(unit,'SearchDepth',1,'LookUnderMasks','all','FollowLinks','off','Type','Block');
                    blocks=unique([blocks(:);inside(:)],'stable');
                end
            end
        end
        original.Solver=get_param(name,'Solver');
        original.StartTime=get_param(name,'StartTime');
        original.StopTime=get_param(name,'StopTime');
        original.MaxStep=get_param(name,'MaxStep');
        original.RelTol=get_param(name,'RelTol');
        original.Masks=maskValues(blocks);
        save('original.mat','original');
        modes={'A'};
        if derived
            modes={'B_matrix'};
        elseif contains(rel,'Neuroinfo21Msk')
            modes={'A','A_fixed','B_ksi','B_average','B_ksi_average','B_subthreshold','B_gain'};
        elseif startsWith(rel,'N02 ') && (startsWith(name,'FFCharacteristic') || startsWith(name,'LongDendriteCells'))
            modes={'A','A_tol'};
        elseif strcmp(name,'MultiSizeCells') && startsWith(rel,'N02 ')
            modes={'A','A_fixed','B_D3','B_D2','B_D1','B_D0'};
        elseif strcmp(name,'PulseNeuronMembraneCapacityTest')
            modes={'A','A_fixed','B_T150','B_T600','A_tol','B_T150_tol','B_T600_tol'};
        elseif strcmp(name,'MN_Renshow_system')
            modes={'A','A_fixed','B_20_open','B_50','B_50_open'};
        end
        for mode=modes
            if isempty(regexp(mode{1},selectMode,'once')), continue; end
            hz=0;
            if ~strcmp(mode{1},'A') && ~endsWith(mode{1},'_tol')
                ix=find(strcmp({spec.batches.group},'Fig5'),1);
                hz=reshape(spec.batches(ix).frequency_hz,1,[]);
                if derived && ~isempty(selectRates)
                    hz=hz(ismember(hz,selectRates));
                end
                if strcmp(name,'PulseNeuronMembraneCapacityTest')
                    hz=[2000 4000];
                elseif strcmp(name,'MN_Renshow_system')
                    hz=[4000 8000];
                    if startsWith(mode{1},'B_50'), hz=[hz 16000 32000]; end
                end
            end
            if startsWith(mode{1},'B_') && ~endsWith(mode{1},'_tol'), hz=[0 hz]; end
            for rate=hz
                if ~isempty(selectRates) && ~ismember(rate,selectRates), continue; end
                for repetition=1:spec.repeat
                    fprintf('SIM %s %s %d #%d\n',name,mode{1},rate,repetition);
                    sub=fullfile(folder,sprintf('%s_%d_%d',mode{1},rate,repetition));mkdir(sub);
                    in=Simulink.SimulationInput(name);
                    in=in.setModelParameter('SignalLogging','on','SignalLoggingName','logsout','ReturnWorkspaceOutputs','on');
                    if rate>0
                        in=in.setModelParameter('SolverType','Fixed-step','Solver','ode4','FixedStep',sprintf('%.17g',1/rate));
                    end
                    changes=edits;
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
                        % Original subsystems only. B_matrix constructs Ns=3,4 separately.
                        for j=1:numel(blocks)
                            b=blocks{j};
                            if endsWith(get_param(b,'ReferenceBlock'),'CSNM LTZone') && ...
                               ~isempty(regexp(b,'/CSNM[12]x[0-3]/','once'))
                                in=in.setBlockParameter(b,'T','10');
                                changes(end+1,:)={b,'T','10'}; %#ok<AGROW>
                            end
                        end
                    end
                    if startsWith(mode{1},'B_') && any(strcmp(name, ...
                            {'MultiSizeCells','PulseNeuronMembraneCapacityTest','MN_Renshow_system'}))
                        [in,changes]=legacyTreatment(in,name,blocks,erase(mode{1},'_tol'));
                    end
                    if strcmp(mode{1},'B_subthreshold'),assert(size(changes,1)==8);end
                    if startsWith(mode{1},'B_'), assert(~isempty(changes),'No original masks matched the requested treatment.'); end
                    if endsWith(mode{1},'_tol')
                        result=toleranceControl(in,blocks,name,changes);
                    else
                        result=runOne(in,blocks,name,changes,derived);
                    end
                    fprintf('EXPORTED %d signals\n',result.logsout.numElements);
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
        fprintf('FAILED %s %s\n',rel,err.message);
        fid=fopen(fullfile(folder,'FAILED.txt'),'w');fprintf(fid,'%s',getReport(err,'extended','hyperlinks','off'));fclose(fid);
    end
    if bdIsLoaded(name), close_system(name,0); end
    if bdIsLoaded(loaded), close_system(loaded,0); end
    if derived && bdIsLoaded('Paper2022'), close_system('Paper2022',0); end
    cd(dest);
end
assert(failed==0,'%d models failed. Inspect FAILED.txt.',failed);
end
function result=toleranceControl(in,blocks,name,changes)
% Change one solver setting on the private copy and restore it between runs.
assert(strcmp(get_param(name,'Solver'),'ode45'));
before=get_param(name,'RelTol');
restore=onCleanup(@() set_param(name,'RelTol',before));
set_param(name,'RelTol','1e-7');
result=runOne(in,blocks,name,changes,false);
assert(str2double(result.solverSettings.RelTol)==1e-7);
end
function result=runOne(in,blocks,name,changes,derived)
% R2023b restores SimulationInput changes before the post-simulation
% callback. Make the intended overrides explicit on the disposable model
% too, and check the recorded mask expressions before restoring them.
if ~derived && ~isempty(changes)
    previous=changes;
    for i=1:size(changes,1)
        previous{i,3}=get_param(changes{i,1},changes{i,2});
    end
    restore=onCleanup(@() restoreValues(previous));
    restoreValues(changes);
    blocks=unique([blocks(:);changes(:,1)],'stable');
end
in=in.setPostSimFcn(@(result) capture(result,blocks,name));
result=sim(in);
if ~derived
    for i=1:size(changes,1)
        assert(strcmp(get_param(changes{i,1},changes{i,2}),changes{i,3}));
    end
end
end
function restoreValues(changes)
for i=1:size(changes,1)
    set_param(changes{i,1},changes{i,2},changes{i,3});
end
end
function [in,changes]=legacyTreatment(in,name,blocks,mode)
changes=cell(0,3);
for i=1:numel(blocks)
    b=blocks{i};
    if ~strcmp(get_param(b,'Parent'),name), continue; end
    label=regexprep(get_param(b,'Name'),'\s+',' ');
    if startsWith(label,'Two-output Pulse Generator')
        if strcmp(name,'MultiSizeCells')
            % Keep exactly one stimulation at 0.5 s. Place other windows
            % outside the 2 s recording, without changing any cell masks.
            generator=1+double(endsWith(label,'2'));
            selected=4-str2double(mode(end));
            for port=1:2
                t=3;
                if 2*(generator-1)+port==selected, t=.5; end
                changes(end+1,:)={b,sprintf('OOn%d',port),num2str(t)}; %#ok<AGROW>
                changes(end+1,:)={b,sprintf('OOff%d',port),num2str(t+.1)}; %#ok<AGROW>
            end
        elseif strcmp(name,'PulseNeuronMembraneCapacityTest')
            changes(end+1,:)={b,'P1',mode(4:end)}; %#ok<AGROW>
        elseif strcmp(name,'MN_Renshow_system') && startsWith(mode,'B_50')
            changes(end+1,:)={b,'P1','20'}; %#ok<AGROW>
        end
    end
    if strcmp(name,'MN_Renshow_system') && endsWith(mode,'_open') && ...
            any(strcmp(label,{'Size3 Cell','Size3 Cell1'}))
        % On the two loop synapses the selected Gain is 4*ksi/gamma.
        % A zero gain silences the return while keeping the observed cell.
        syn=[b '/Synapse3'];
        assert(strcmp(get_param(syn,'UseKsi'),'on'),'Unexpected feedback mask');
        changes(end+1,:)={syn,'ksi','0'}; %#ok<AGROW>
    end
end
expected=1;
if strcmp(name,'MultiSizeCells'), expected=8; end
if strcmp(mode,'B_20_open'), expected=2; end
if strcmp(mode,'B_50_open'), expected=3; end
assert(size(changes,1)==expected,'Incomplete treatment for %s / %s',name,mode);
for i=1:size(changes,1)
    in=in.setBlockParameter(changes{i,1},changes{i,2},changes{i,3});
end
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
        ports(end+1)=p;rows(end+1,:)={key,regexprep(b,'[\r\n]+',' '),k}; %#ok<AGROW>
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
function result=capture(simout,blocks,name)
% In R2023b the return of setPostSimFcn replaces the simulation output.
% Retain the time series, task metadata and effective masks together.
result=struct();
result.logsout=simout.logsout;
result.metadata=simout.SimulationMetadata;
result.solverSettings=struct('Solver',get_param(name,'Solver'),'FixedStep',get_param(name,'FixedStep'),'RelTol',get_param(name,'RelTol'));
result.effectiveMasks=maskValues(blocks);
end
function restore_session(oldDir,oldPath)
bdclose('all');cd(oldDir);path(oldPath);
end
