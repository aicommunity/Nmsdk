function n02_body(src,dest,e)
models=["FFCharacteristic","FFCharacteristicBySize"];
if nargin<3, e=7; else, models=models(1); end
if ~isfolder(dest), mkdir(dest); end
previous=pwd;
restore=onCleanup(@() cd(previous));
cd(dest);
Simulink.fileGenControl('set','CacheFolder',dest,'CodeGenFolder',dest);
addpath(src);
load_system(fullfile(src,'NeuroModelerLibrary.mdl'));
folder=fullfile(src,'N02 Typical neuron model activity tests');
for name=models
    mdl=char(name);
    load_system(fullfile(folder,[mdl '.mdl']));
    blocks=find_system(mdl,'SearchDepth',1,'RegExp','on','BlockType','SubSystem','Name','^Frequency\s+counter[0-9]*$');
    assert(numel(blocks)==9);
    ids={};
    for j=1:numel(blocks)
        lines=get_param(blocks{j},'LineHandles');
        port=get_param(lines.Inport(1),'SrcPortHandle');
        cellpath=get_param(port,'Parent');
        ph=get_param(cellpath,'PortHandles');
        if numel(ph.Outport)==2, continue; end
        assert(numel(ph.Outport)==3);
        sid=get_param(blocks{j},'SID');
        ids{end+1}=sid;
        for k=[1 3]
            key=sprintf('x%s_%d',sid,k);
            set_param(ph.Outport(k),'DataLogging','on','DataLoggingNameMode','Custom','DataLoggingName',key);
        end
    end
    assert(numel(ids)==8);
    for trial=1:2
        in=Simulink.SimulationInput(mdl);
        in=in.setModelParameter('SignalLogging','on','SignalLoggingName','logsout','ReturnWorkspaceOutputs','on','RelTol',sprintf('1e-%d',e));
        out=sim(in);
        for j=1:numel(ids)
            for k=[1 3]
                key=sprintf('x%s_%d',ids{j},k);
                v=out.logsout.getElement(key).Values;
                writematrix([v.Time(:) double(v.Data(:))],sprintf('%s-%d-%s.csv',mdl,trial,key));
            end
        end
        fprintf('%s %d %s %s\n',mdl,trial,get_param(mdl,'Solver'),version('-release'));
    end
    close_system(mdl,0);
end
end
