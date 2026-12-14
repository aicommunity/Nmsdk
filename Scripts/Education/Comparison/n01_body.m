function n01_body(src,dest,e)
% Observe the body drive before the LTZone filter and all outputs on a private copy.
if nargin<3, e=7; end
assert(ismember(e,[7 9 11]))
assert(~isfolder(dest))
mkdir(dest)
src=char(src);dest=char(dest);
previous=pwd;
restore=onCleanup(@()cd(previous));
cd(dest)
Simulink.fileGenControl('set','CacheFolder',dest,'CodeGenFolder',dest);
folder='N01 Simple neuron activity tests (old model)';
copyfile(fullfile(src,'NeuroModelerLibrary.mdl'),dest)
copyfile(fullfile(src,folder),fullfile(dest,folder))
load_system(fullfile(dest,'NeuroModelerLibrary.mdl'))
assert(bdIsLoaded('NeuroModelerLibrary'))
for model=["SimpleNeuronTest","NeuronSizeActivity","PresynapticInhibition"]
    mdl=char(model);
    load_system(fullfile(dest,folder,[mdl '.mdl']))
    assert(strcmp(get_param(mdl,'Solver'),'ode45'))
    blocks=find_system(mdl,'SearchDepth',1,'RegExp','on','Name','NewNeuron');
    blocks=blocks(~strcmp(blocks,mdl));
    keys={}; meta={};
    for j=1:numel(blocks)
        b=blocks{j};
        sid=get_param(b,'SID');
        link=get_param(b,'ReferenceBlock');
        zone=[b '/LTZone v0.1'];
        line=get_param(zone,'LineHandles');
        port=get_param(line.Inport(1),'SrcPortHandle');
        gain=get_param(port,'Parent');
        assert(strcmp(get_param(gain,'BlockType'),'Gain'))
        ph=get_param(b,'PortHandles');
        ports=[port ph.Outport(:)'];
        assert(numel(ports)==4)
        for k=1:4
            key=sprintf('x%s_%d',sid,k-1);
            set_param(ports(k),'DataLogging','on','DataLoggingNameMode','Custom','DataLoggingName',key)
            keys{end+1}=key;
        end
        meta(end+1,:)={sid,strtrim(strrep(get_param(b,'Name'),newline,' ')),strrep(link,newline,' '),get_param(gain,'Name'),get_param(gain,'Gain')};
    end
    ph=get_param([mdl '/Two-output Pulse Generator'],'PortHandles');
    keys{end+1}='stimulus';
    set_param(ph.Outport(1),'DataLogging','on','DataLoggingNameMode','Custom','DataLoggingName','stimulus')
    writecell(meta,[mdl '-ports.csv'])
    for trial=1:2
        in=Simulink.SimulationInput(mdl);
        in=in.setModelParameter('SignalLogging','on','SignalLoggingName','logsout','ReturnWorkspaceOutputs','on','RelTol',sprintf('1e-%d',e));
        out=sim(in);
        for j=1:numel(keys)
            key=keys{j};
            v=out.logsout.getElement(key).Values;
            assert(numel(v.Time)==numel(v.Data))
            writematrix([v.Time(:) double(v.Data(:))],sprintf('%s-%d-%s.csv',mdl,trial,key));
        end
        fprintf('OBSERVED %s %d %d %s %s\n',mdl,trial,numel(keys),get_param(mdl,'Solver'),version('-release'))
    end
    writecell({version,get_param(mdl,'Solver'),e,get_param(mdl,'MaxStep')},[mdl '-settings.csv'])
    close_system(mdl,0)
end
end
