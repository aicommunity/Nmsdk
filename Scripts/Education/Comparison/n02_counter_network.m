function n02_counter_network(src,dest,mode)
% Log both ports of each counter without modifying the saved models.
if ~isfolder(dest), mkdir(dest); end
cd(dest);
Simulink.fileGenControl('set','CacheFolder',dest,'CodeGenFolder',dest);
addpath(src);
load_system(fullfile(src,'NeuroModelerLibrary.mdl'));
folder=fullfile(src,'N02 Typical neuron model activity tests');
for name=["FFCharacteristic","FFCharacteristicBySize"]
    mdl=char(name);
    load_system(fullfile(folder,[mdl '.mdl']));
    blocks=find_system(mdl,'SearchDepth',1,'RegExp','on','BlockType','SubSystem','Name','^Frequency\s+counter[0-9]*$');
    assert(numel(blocks)==9);
    info={};
    for j=1:numel(blocks)
        lines=get_param(blocks{j},'LineHandles');
        port=get_param(lines.Inport(1),'SrcPortHandle');
        ph=get_param(blocks{j},'PortHandles');
        sid=get_param(blocks{j},'SID');
        label=regexprep(get_param(get_param(port,'Parent'),'Name'),'\s+',' ');
        info(end+1,:)={sid,label,get_param(port,'PortNumber')};
        if mode>=1
        detect=get_param([blocks{j} sprintf('/Detect\nIncrease')],'PortHandles');
        set_param(detect.Outport(1),'DataLogging','on','DataLoggingNameMode','Custom','DataLoggingName',['d' sid]);
        end
        if mode==2
            % Parallel observer, retaining the original feedback and counter.
            prev=['Prev' sid]; edge=['Edge' sid]; acc=['Acc' sid]; total=['Total' sid];
            add_block('simulink/Discrete/Memory',[mdl '/' prev]);
            add_block('simulink/Logic and Bit Operations/Relational Operator',[mdl '/' edge],'Operator','>');
            add_block('simulink/Discrete/Memory',[mdl '/' acc]);
            add_block('simulink/Math Operations/Add',[mdl '/' total],'OutDataTypeStr','double');
            add_block('simulink/Sinks/Terminator',[mdl '/End' sid]);
            a=get_param([mdl '/' prev],'PortHandles');
            b=get_param([mdl '/' edge],'PortHandles');
            add_line(mdl,port,a.Inport(1));
            add_line(mdl,port,b.Inport(1));
            add_line(mdl,[prev '/1'],[edge '/2']);
            add_line(mdl,[edge '/1'],[total '/1']);
            add_line(mdl,[acc '/1'],[total '/2']);
            add_line(mdl,[total '/1'],[acc '/1']);
            add_line(mdl,[total '/1'],['End' sid '/1']);
            z=get_param([mdl '/' total],'PortHandles');
            set_param(z.Outport(1),'DataLogging','on','DataLoggingNameMode','Custom','DataLoggingName',['z' sid]);
        end
        set_param(port,'DataLogging','on','DataLoggingNameMode','Custom','DataLoggingName',['x' sid]);
        set_param(ph.Outport(1),'DataLogging','on','DataLoggingNameMode','Custom','DataLoggingName',['y' sid]);
    end
    writetable(cell2table(info,'VariableNames',{'SID','source','port'}),[mdl '.csv']);
    for trial=1:2
        in=Simulink.SimulationInput(mdl);
        in=in.setModelParameter('SignalLogging','on','SignalLoggingName','logsout','ReturnWorkspaceOutputs','on');
        out=sim(in);
        for j=1:numel(blocks)
            sid=info{j,1};
            keys='xydz';
            for prefix=keys(1:2+mode)
                v=out.logsout.getElement([prefix sid]).Values;
                writematrix([v.Time(:) double(v.Data(:))],sprintf('%s-%d-%s%s.csv',mdl,trial,prefix,sid));
            end
        end
        fprintf('%s %d %s %s\n',mdl,trial,get_param(mdl,'Solver'),version('-release'));
    end
    close_system(mdl,0);
end
end
