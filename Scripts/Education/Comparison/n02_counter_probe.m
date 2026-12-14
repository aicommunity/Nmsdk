function n02_counter_probe(src,dest)
% Exercise exact N02 counter copies with a known sequence on a fixed grid.
if ~isfolder(dest), mkdir(dest); end
cd(dest);
Simulink.fileGenControl('set','CacheFolder',dest,'CodeGenFolder',dest);
load_system(fullfile(src,'NeuroModelerLibrary.mdl'));
folder=fullfile(src,'N02 Typical neuron model activity tests');
data={};
for name=["MultiSizeCells","FFCharacteristic","FFCharacteristicBySize"]
    mdl=char(name);
    load_system(fullfile(folder,[mdl '.mdl']));
    blocks=find_system(mdl,'SearchDepth',1,'RegExp','on','BlockType','SubSystem','Name','^Frequency\s+counter[0-9]*$');
    fprintf('%s %d\n',mdl,numel(blocks));
    if name=="MultiSizeCells"
        assert(isempty(blocks));
        close_system(mdl,0);
        continue
    end
    assert(~isempty(blocks));
    lab='N02CounterStudy';
    new_system(lab);
    set_param(lab,'Solver','FixedStepDiscrete','FixedStep','0.001');
    add_block('simulink/Sources/From Workspace',[lab '/in'],'VariableName','pulses','Interpolate','off','OutputAfterFinalValue','Holding final value','SampleTime','0.001');
    for j=1:numel(blocks)
        id=sprintf('c%d',j);
        add_block(blocks{j},[lab '/' id]);
        add_block('simulink/Sinks/To Workspace',[lab '/out' id],'VariableName',id,'SaveFormat','Array');
        add_line(lab,'in/1',[id '/1']);
        add_line(lab,[id '/1'],['out' id '/1']);
    end
    for last=[66 132 1000]
      for boundary=0:1
        t=(0:last)';
        x=double(ismember(t,[5 6 15 16 25 26 last+1-boundary]));
        in=Simulink.SimulationInput(lab);
        in=in.setVariable('pulses',[t/1000 x]);
        in=in.setModelParameter('StopTime',num2str(last/1000));
        out=sim(in);
        predicted=cumsum([0;diff(x)>0]);
        for j=1:numel(blocks)
            y=out.get(sprintf('c%d',j));
            assert(isequal(double(y(:)),[0;predicted(1:end-1)]));
            data(end+1,:)={mdl,get_param(blocks{j},'SID'),get_param(mdl,'StopTime'),last,numel(y),predicted(end),y(end),version('-release')};
        end
      end
    end
    close_system(lab,0);
    close_system(mdl,0);
end
writetable(cell2table(data,'VariableNames',{'model','SID','source_stop_s','duration_ms','samples','rises','final_output','release'}),fullfile(dest,'Counters.csv'));
end
