function synapse_gate(src,dest,hz)
if nargin<3, hz=8000; end
assert(ismember(hz,[2000 4000 8000 16000 32000 64000]))
step=sprintf('%.17g',1/hz);
assert(~isfolder(dest))
mkdir(dest)
old=pwd;
restore=onCleanup(@()cd(old));
cd(dest)
Simulink.fileGenControl('set','CacheFolder',dest,'CodeGenFolder',dest);
load_system(fullfile(src,'NeuroModelerLibrary.mdl'));
source='NeuroModelerLibrary/Neuron Elements/CSNM Synapse';
load_system('simulink')
m='GateComparison';
new_system(m)
cleanup=onCleanup(@()close_system(m,0));
set_param(m,'Solver','ode1','FixedStep',step,'StopTime','1',...
    'ReturnWorkspaceOutputs','on','SaveOutput','off');
add_block('simulink/Sources/Pulse Generator',[m '/Input'],'PulseType','Sample based',...
    'SampleTime',step,'Period',num2str(2*hz),'PulseWidth',num2str(hz/1000),'PhaseDelay',num2str(0.96*hz));
labels={'Input','K15','K20','K30'};
coeff=[1.5 2 3];
for j=1:4
    label=labels{j};
    if j>1
        b=[m '/' label];
        add_block(source,b);
        set_param(b,'UseKsi','on','ksi',num2str(coeff(j-1)),'Rs','2e7',...
            'SecretionTC','0.001','DecompositionTC','0.005','Weight','1','U0','-0.07','sign','off');
        assert(strcmp(get_param(b,'ReferenceBlock'),source))
        add_line(m,'Input/1',[label '/1']);
    end
    add_block('simulink/Sinks/To Workspace',[m '/' label 'Log'],'VariableName',label,'SaveFormat','Timeseries');
    add_line(m,[label '/1'],[label 'Log/1']);
end
for trial=1:2
    result=sim(m);
    for j=1:4
        v=result.get(labels{j});
        if j==1, data=v.Time(:); end
        assert(isequal(v.Time(:),data(:,1)))
        data(:,j+1)=double(v.Data(:));
    end
    assert(all(isfinite(data),'all'))
    if trial==1, first=data; else, assert(isequal(data,first)); end
    writematrix(data,sprintf('trial%d.csv',trial))
end
info=ver('simulink');
fid=fopen('settings.csv','w');
fprintf(fid,'matlab,simulink,solver,step,block,k,enabled,R,weight,emf,secretion,decay\n');
for j=2:4
    b=[m '/' labels{j}];
    fprintf(fid,'%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s\n',version,info.Version,get_param(m,'Solver'),...
        get_param(m,'FixedStep'),get_param(b,'ReferenceBlock'),get_param(b,'ksi'),get_param(b,'UseKsi'),...
        get_param(b,'Rs'),get_param(b,'Weight'),get_param(b,'U0'),get_param(b,'SecretionTC'),get_param(b,'DecompositionTC'));
end
fclose(fid);
disp(data(round(.96*hz)+(1:10),:))
end
