function run_all_experiments(source, dest, selectModel, selectMode, selectRates, historical, relTol)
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
    run_all_experiments([],fullfile(base,'sizebody1'),'N02 .*/MultiSizeCells.mdl','^B_D[0-3](_tol)?$',0,false,'1e-9');
    export_runs(fullfile(base,'sizebody1'));
    run_all_experiments([],fullfile(base,'n01tol'),'N01 .*/(NeuronSizeActivity|PresynapticInhibition|SimpleNeuronTest)','^A_tol$',0);
    export_runs(fullfile(base,'n01tol'));
    run_all_experiments([],fullfile(base,'n02tol'),'N02 .*/(FFCharacteristic|LongDendriteCells)','^A_tol$',0);
    run_all_experiments([],fullfile(base,'n02special'),'N02 .*/(ChemicalVersusElectricSynapse|OscillationSystem|PacemakerCells|PotentialDependentChannels)','^A_tol$',0);
    export_runs(fullfile(base,'n02special'));
    run_all_experiments([],fullfile(base,'linked9'),'N02 .*/(ChemicalVersusElectricSynapse|OscillationSystem).mdl','^A_tol$',0,false,'1e-9');
    export_runs(fullfile(base,'linked9'));
    run_all_experiments([],fullfile(base,'n03tol'),'N03 ','_tol$',0);
    run_all_experiments([],fullfile(base,'n05tol'),'MN_Renshow_system','_tol$',0);
    earlier=fullfile(sdk,'.lab','NeuroMatlab2015');
    if isfolder(earlier)
        run_all_experiments(earlier,fullfile(base,'ceur2015'),'MultiSizeCells|MN_Renshow_system', ...
            '^A$|^B_D[0-3]$|^B_50(_open)?(_tol)?$|^B_T35(_open)?_tol$',0,true);
        export_runs(fullfile(base,'ceur2015'));
    end
    run_all_experiments([],fullfile(base,'n05fine'),'MN_Renshow_system','_fine$',0);
    if isfolder(earlier)
        run_all_experiments(earlier,fullfile(base,'oldlong'),'MN_Renshow_system','^B_(50|T35)_long$',0,true);
        export_runs(fullfile(base,'oldlong'));
    end
    run_all_experiments([],fullfile(base,'newlong'),'MN_Renshow_system','^B_(50|T35)(_open)?_long$',0);
    if isfolder(earlier)
        run_all_experiments(earlier,fullfile(base,'oldhalf'),'MN_Renshow_system','^B_T(345|350)_long$',0,true);
        export_runs(fullfile(base,'oldhalf'));
    end
    run_all_experiments([],fullfile(base,'newhalf'),'MN_Renshow_system','^B_T(345|350)(_open)?_long$',0);
    export_runs(fullfile(base,'newhalf'));
    run_all_experiments([],fullfile(base,'n05precision'),'MN_Renshow_system','^B_(50(_open)?|T345_open|T350_open)_long$',0,false,'1e-9');
    export_runs(fullfile(base,'n05precision'));
    run_all_experiments([],fullfile(base,'pacebody1'),'N02 .*/PacemakerCells.mdl','^A(_tol)?$',0);
    export_runs(fullfile(base,'pacebody1'));
    for e=[7 9]
        destBody=fullfile(base,sprintf('motorbody%d',e));
        run_all_experiments([],destBody,'N05 .*/MN_Renshow_system.mdl','^B_50_long$',0,false,sprintf('1e-%d',e));
        export_runs(destBody);
    end
    run_all_experiments([],fullfile(base,'n05tol11'),'MN_Renshow_system','^B_T350_open_long$',0,false,'1e-11');
    export_runs(fullfile(base,'n05tol11'));
    open_mat_edges(fullfile(base,'n05tol11'),fullfile(base,'open35-bits.csv'));
    if isfolder(earlier)
        return_mat_edges(base,fullfile(base,'return-bits.csv'));
    end
    export_runs(fullfile(base,'newlong'));
    export_runs(fullfile(base,'n05fine'));
    export_runs(fullfile(base,'n05tol'));
    export_runs(fullfile(base,'n03tol'));
    run_all_experiments([],fullfile(base,'n03ratio'),'N03 ','^C_',0);
    export_runs(fullfile(base,'n03ratio'));
    n03_resolution(fullfile(base,'n03resolution'));
    export_runs(fullfile(base,'n02tol'));
    run_all_experiments([],fullfile(base,'n02fine1'),'N02 .*/LongDendriteCells','^A_fine$',0);
    export_runs(fullfile(base,'n02fine1'));
    export_runs(fullfile(base,'baseline1'),fullfile(base,'primary1'),fullfile(base,'fixed1'),fullfile(base,'paper2'),fullfile(base,'legacy1'));
    run_body_experiments(fullfile(base,'body'));
    return
end
if isempty(source), source=fullfile(sdk,'.lab','NeuroMatlab'); end
if nargin<3, selectModel='.*'; end
if nargin<4, selectMode='.*'; end
if nargin<5, selectRates=[]; end
if nargin<6, historical=false; end
if nargin<7, relTol='1e-7'; end
assert(any(strcmp(relTol,{'1e-7','1e-9','1e-11'})));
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
if istable(historical)
    files=historical;
    historical=true;
elseif historical
    files=readtable(fullfile(audit,'MATLAB','Sources2015.csv'),'TextType','string');
    files=files(files.series_id>0,:);
else
    files=readtable(fullfile(audit,'MATLAB','Sources.csv'),'TextType','string');
end
spec=jsondecode(fileread(fullfile(audit,'Experiments','experiments.json')));
failed=0;
for i=1:height(files)
    rel=char(files.model(i));
    if strcmp(rel,'NeuroModelerLibrary.mdl') || isempty(regexp(rel,selectModel,'once')), continue; end
    derived=strcmp(selectMode,'^B_matrix$') && contains(rel,'Neuroinfo21Msk');
    if strcmp(selectMode,'^B_matrix$') && ~derived, continue; end
    seriesID=i+100*derived;
    if historical, seriesID=files.series_id(i); end
    folder=fullfile(dest,sprintf('%03d',seriesID)); mkdir(folder);
    fid=fopen(fullfile(folder,'source.txt'),'w');fprintf(fid,'%s\n%s\n',rel,char(files.sha256(i)));fclose(fid);
    [subpath,name,~]=fileparts(rel);
    loaded=name;
    try
        cd(fullfile(snapshot,subpath));
        if ~bdIsLoaded('NeuroModelerLibrary'), load_system(library); end
        fprintf('MODEL %d %s\n',seriesID,rel);
        load_system(fullfile(snapshot,rel));
        cd(folder);
        gridStudy=strcmp(name,'PulseNeuronMembraneCapacityTest') && startsWith(selectMode,'^Grid_');
        afferent=gridStudy || (strcmp(name,'PulseNeuronMembraneCapacityTest') && any(strcmp(selectMode,{'^Aff_','^Aff_.*_fine$'})));
        multi=strcmp(name,'PulseNeuronMembraneCapacityTest') && any(strcmp(selectMode,{'^MS_tol$','^MS_grid_tol$','^MS_orig$','^MS_loop_tol$'}));
        if multi || afferent, probes=n03_multistate(name,selectMode); end
        if afferent, n03_afferent(name); end
        if gridStudy
            gridMode=selectMode(2:end-1);
            neu12_grid(name,gridMode,jsondecode(fileread(fullfile(audit,'Experiments','NEU12.json'))));
        end
        blocks=find_system(name,'LookUnderMasks','none','FollowLinks','off','Type','Block');
        edits=cell(0,3);
        if derived
            [name,blocks,edits]=paper2022(loaded);
        end
        sizeStudy=strcmp(name,'MultiSizeCells') && strcmp(selectMode,'^B_D[0-3](_tol)?$');
        if sizeStudy
            % Keep existing block numbers. Observe unused Potential ports on the copy.
            for n=[1 2 3 4 6]
                label=sprintf('Size%d Cell',n);
                if n==1, label='Size Cell'; end
                cellPath=[name '/' label];
                ph=get_param(cellPath,'PortHandles');
                assert(numel(ph.Outport)==3 && get_param(ph.Outport(3),'Line')==-1);
                sink=add_block('built-in/Terminator',sprintf('%s/Body%d',name,n));
                sh=get_param(sink,'PortHandles');
                add_line(name,ph.Outport(3),sh.Inport(1),'autorouting','on');
            end
        end
        if strcmp(name,'PacemakerCells') && strcmp(selectMode,'^A(_tol)?$')
            count=0;
            for j=1:numel(blocks)
                cellPath=blocks{j};
                if ~strcmp(get_param(cellPath,'Parent'),name) || ...
                        ~contains(get_param(cellPath,'Name'),'Pacemaker'), continue; end
                ph=get_param(cellPath,'PortHandles');
                assert(numel(ph.Outport)==3 && get_param(ph.Outport(3),'Line')==-1);
                sink=add_block('built-in/Terminator',sprintf('%s/Body%d',name,j));
                sh=get_param(sink,'PortHandles');
                add_line(name,ph.Outport(3),sh.Inport(1),'autorouting','on');
                count=count+1;
            end
            assert(count==9);
        end
        if strcmp(name,'MN_Renshow_system') && strcmp(selectMode,'^B_50_long$')
            labels={'Size3 Cell','Simple Cell'};
            for j=1:2
                ph=get_param([name '/' labels{j}],'PortHandles');
                assert(numel(ph.Outport)==3 && get_param(ph.Outport(3),'Line')==-1);
                sink=add_block('built-in/Terminator',sprintf('%s/Body%d',name,j));
                sh=get_param(sink,'PortHandles');
                add_line(name,ph.Outport(3),sh.Inport(1),'autorouting','on');
            end
        end
        [ports,portMap]=instrument(blocks);
        assert(~isempty(ports),'No available signals');
        writetable(portMap,'ports.csv');
        if multi || afferent, blocks=[blocks(:);probes]; end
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
        resolutionStudy=strcmp(name,'PulseNeuronMembraneCapacityTest') && strcmp(selectMode,'^D_');
        ratioStudy=strcmp(name,'PulseNeuronMembraneCapacityTest') && strcmp(selectMode,'^C_');
        if ratioStudy
            % Keep the original port indices. Deactivate only the outer
            % links on the disposable model, never edit the library.
            [blocks,dendrites]=capacityMasks(blocks);
        end
        original.Solver=get_param(name,'Solver');
        original.StartTime=get_param(name,'StartTime');
        original.StopTime=get_param(name,'StopTime');
        original.MaxStep=get_param(name,'MaxStep');
        original.RelTol=get_param(name,'RelTol');
        original.Masks=maskValues(blocks);
        save('original.mat','original');
        modes={'A'};
        resetStudy=strcmp(name,'PotentialDependentChannels') && strcmp(selectMode,'^Reset_');
        if gridStudy
            modes={gridMode};
        elseif afferent
            modes={'Aff_000_tol','Aff_025_tol','Aff_050_tol','Aff_100_tol'};
            if endsWith(selectMode,'_fine$'), modes={'Aff_025_fine','Aff_050_fine','Aff_100_fine'}; end
        elseif resetStudy
            modes={'Reset_hold_tol','Reset_once_tol','Reset_twice_tol'};
        elseif multi
            modes={selectMode(2:end-1)};
        elseif resolutionStudy
            % D_e_h uses RelTol = 10^-e, MaxStep = 1 ms / h. Original linked model.
            modes={'D_3_1','D_3_2','D_3_4','D_3_8','D_3_16','D_3_32', ...
                   'D_5_1','D_7_1','D_9_1','D_11_1','D_7_8','D_9_8'};
        elseif ratioStudy
            modes={'C_native','C_native_tol','C_slow10','C_slow10_tol','C_fast10','C_fast10_tol'};
        elseif derived
            modes={'B_matrix'};
        elseif contains(rel,'Neuroinfo21Msk')
            modes={'A','A_fixed','B_ksi','B_average','B_ksi_average','B_subthreshold','B_gain'};
        elseif startsWith(rel,'N01 ') && any(strcmp(name,{'NeuronSizeActivity','PresynapticInhibition','SimpleNeuronTest'}))
            modes={'A','A_tol'};
        elseif startsWith(rel,'N02 ') && startsWith(name,'LongDendriteCells') && strcmp(selectMode,'^A_fine$')
            modes={'A_fine'};
        elseif startsWith(rel,'N02 ') && (startsWith(name,'FFCharacteristic') || startsWith(name,'LongDendriteCells') ...
                || any(strcmp(name,{'ChemicalVersusElectricSynapse','OscillationSystem','PacemakerCells','PotentialDependentChannels'})))
            modes={'A','A_tol'};
        elseif strcmp(name,'MultiSizeCells') && startsWith(rel,'N02 ')
            modes={'A','A_fixed','B_D3','B_D2','B_D1','B_D0'};
            if sizeStudy, modes=[modes {'B_D3_tol','B_D2_tol','B_D1_tol','B_D0_tol'}]; end
        elseif strcmp(name,'PulseNeuronMembraneCapacityTest')
            modes={'A','A_fixed','B_T150','B_T600','A_tol','B_T150_tol','B_T600_tol'};
        elseif strcmp(name,'MN_Renshow_system')
            modes={'A','A_fixed','B_20_open','B_50','B_50_open', ...
                   'A_tol','B_20_open_tol','B_50_tol','B_50_open_tol', ...
                   'B_T35_tol','B_T35_open_tol','B_50_fine','B_50_open_fine', ...
                   'B_50_long','B_50_open_long','B_T35_long','B_T35_open_long', ...
                   'B_T345_long','B_T345_open_long','B_T350_long','B_T350_open_long'};
        end
        for mode=modes
            if isempty(regexp(mode{1},selectMode,'once')), continue; end
            hz=0;
            fine=endsWith(mode{1},'_fine');
            extended=endsWith(mode{1},'_long');
            controlled=resolutionStudy || fine || extended || endsWith(mode{1},'_tol');
            if ~any(strcmp(mode{1},{'A','MS_orig'})) && ~controlled && ~ratioStudy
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
            if startsWith(mode{1},'B_') && ~controlled, hz=[0 hz]; end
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
                    if afferent
                        u=sscanf(regexprep(mode{1},'^Grid_','Aff_'),'Aff_%d')/1000;
                        level=sprintf('%.3f',u);
                        changes={[name '/StartError'],'After',level;[name '/EndError'],'After',level};
                        in=in.setModelParameter('StopTime','3.2');
                    end
                    if resetStudy
                        generator=[name '/Two-output' newline 'Pulse Generator'];
                        assert(strcmp(get_param(generator,'P1'),'200') && strcmp(get_param(generator,'P2'),'200'));
                        % Two excitations, with zero, one or two inhibitory pulses.
                        off={'0.25','0.3','0.5'};
                        idx=find(strcmp(modes,mode{1}));
                        changes={generator,'OOff1','0.4';generator,'OOff2',off{idx}};
                        if idx==1, changes{2,3}='1.2'; changes(end+1,:)={generator,'OOn2','1.1'}; end
                        in=in.setModelParameter('StopTime','0.7');
                    end
                    if ratioStudy && ~startsWith(mode{1},'C_native')
                        target=dendrites{1+startsWith(mode{1},'C_slow10')};
                        for param={'ACm','ECm'}
                            changes(end+1,:)={target,param{1},'1e-8'}; %#ok<AGROW>
                            in=in.setBlockParameter(target,param{1},'1e-8');
                        end
                    end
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
                        [in,changes]=legacyTreatment(in,name,blocks,regexprep(mode{1},'_(tol|fine|long)$',''));
                    end
                    if strcmp(mode{1},'B_subthreshold'),assert(size(changes,1)==8);end
                    if startsWith(mode{1},'B_'), assert(~isempty(changes),'No original masks matched the requested treatment.'); end
                    if extended
                        generator=[name '/Two-output' newline 'Pulse Generator'];
                        assert(strcmp(get_param(generator,'OOff1'),'1'));
                        changes(end+1,:)={generator,'OOff1','14.5'}; %#ok<AGROW>
                        in=in.setBlockParameter(generator,'OOff1','14.5');
                        in=in.setModelParameter('StopTime','14.5');
                    end
                    if resolutionStudy
                        pair=sscanf(mode{1},'D_%d_%d');
                        assert(isempty(changes) && numel(pair)==2);
                        result=resolutionControl(in,blocks,name,changes,pair);
                    elseif controlled
                        result=toleranceControl(in,blocks,name,changes,fine,relTol);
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
function result=resolutionControl(in,blocks,name,changes,pair)
assert(strcmp(get_param(name,'Solver'),'ode45'));
before=get_param(name,'MaxStep');
% The MDL stores auto. Its original run reports MaxStepSize=0.001.
assert(strcmp(before,'auto') && str2double(get_param(name,'RelTol'))==.001);
restoreStep=onCleanup(@() set_param(name,'MaxStep',before));
set_param(name,'MaxStep',sprintf('%.17g',.001/pair(2)));
result=toleranceControl(in,blocks,name,changes,false,sprintf('1e-%d',pair(1)));
end
function result=toleranceControl(in,blocks,name,changes,fine,relTol)
% The fine control changes only MaxStep relative to its paired tolerance control.
assert(strcmp(get_param(name,'Solver'),'ode45'));
before=get_param(name,'RelTol');
restore=onCleanup(@() set_param(name,'RelTol',before));
set_param(name,'RelTol',relTol);
if fine
    step=get_param(name,'MaxStep');
    restoreStep=onCleanup(@() set_param(name,'MaxStep',step));
    set_param(name,'MaxStep','0.00003125');
end
result=runOne(in,blocks,name,changes,false);
assert(str2double(result.solverSettings.RelTol)==str2double(relTol));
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
        elseif strcmp(name,'MN_Renshow_system') && any(startsWith(mode,{'B_T345','B_T350'}))
            % The source generator counts whole samples. Halve its sampling
            % interval and keep width and the second period fixed in seconds.
            % T350 is the same 35 ms input as T35 on this finer grid.
            assert(str2double(get_param(b,'ST'))==0.001 && str2double(get_param(b,'PW'))==1);
            samples=69+startsWith(mode,'B_T350');
            changes(end+1,:)={b,'P1',num2str(samples)}; %#ok<AGROW>
            changes(end+1,:)={b,'P2',num2str(2*str2double(get_param(b,'P2')))}; %#ok<AGROW>
            changes(end+1,:)={b,'PW','2'}; %#ok<AGROW>
            changes(end+1,:)={b,'ST','0.0005'}; %#ok<AGROW>
        elseif strcmp(name,'MN_Renshow_system') && startsWith(mode,'B_T35')
            % Separate 35 ms grid-reading hypothesis for CEUR 2015 Fig. 10.
            changes(end+1,:)={b,'P1','35'}; %#ok<AGROW>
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
if any(strcmp(mode,{'B_50_open','B_T35_open'})), expected=3; end
if any(startsWith(mode,{'B_T345','B_T350'})), expected=4+2*endsWith(mode,'_open'); end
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
function [blocks,dendrites]=capacityMasks(blocks)
dendrites=cell(2,1);
for i=1:numel(blocks)
    b=blocks{i};
    label=regexprep(get_param(b,'Name'),'\s+',' ');
    j=find(strcmp(label,{'Simple Cell MembraneCap','Simple Cell MembraneCap[2]'}));
    if isempty(j), continue; end
    assert(strcmp(get_param(b,'LinkStatus'),'resolved'));
    set_param(b,'LinkStatus','inactive');
    inner=find_system(b,'SearchDepth',1,'LookUnderMasks','all','FollowLinks','off','Type','Block');
    for k=1:numel(inner)
        m=inner{k};
        membrane=regexprep(get_param(m,'Name'),'\s+',' ');
        if ~any(strcmp(membrane,{'Simple Membrane','Simple Membrane1'})), continue; end
        c=1e-7;
        if strcmp(membrane,'Simple Membrane')
            dendrites{j}=m;
            if j==1, c=1e-9; end
        end
        for param={'ACm','ECm'}
            assert(str2double(get_param(m,param{1}))==c);
        end
        for param={'ARm','ERm'}
            assert(str2double(get_param(m,param{1}))==1e7);
        end
        blocks{end+1,1}=m; %#ok<AGROW>
    end
end
assert(all(~cellfun(@isempty,dendrites)));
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
