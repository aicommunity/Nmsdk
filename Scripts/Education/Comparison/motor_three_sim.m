function motor_three_sim(source,dest)
assert(~isfolder(dest)); mkdir(dest);
old=pwd; cleaner=onCleanup(@()cd(old));
cd(dest)
name='MN_Renshow_system';
copyfile(fullfile(source,'NeuroModelerLibrary.mdl'),pwd);
copyfile(fullfile(source,'N05 Reflexive inhibition',[name '.mdl']),pwd);
load_system(fullfile(pwd,'NeuroModelerLibrary.mdl'));
load_system(fullfile(pwd,[name '.mdl']));
gen=[name '/Two-output' newline 'Pulse Generator'];
set_param(gen,'P1','20','OOff1','2');
set_param(name,'StopTime','2','Solver','ode45','RelTol','1e-9','SignalLogging','on','SignalLoggingName','logsout');
blocks={gen,[name '/Size3 Cell'],[name '/Simple Cell'],[name '/Size3 Cell1'],[name '/Simple Cell1']};
for j=[2 4]
    b=blocks{j};
    for k=2:3
        syn=[b '/Synapse' num2str(k)];
        assert(strcmp(get_param(syn,'UseKsi'),'on'));
        if k==2, value='0.4'; elseif j==2, value='0'; else, value='0.2'; end
        set_param(syn,'ksi',value);
    end
end
for j=1:5
    p=get_param(blocks{j},'PortHandles');
    set_param(p.Outport(1),'DataLogging','on','DataLoggingNameMode','Custom','DataLoggingName',sprintf('port%d',j));
end
for rep=1:2
    result=sim(name,'ReturnWorkspaceOutputs','on');
    fid=fopen(sprintf('settings%d.txt',rep),'w');
    fprintf(fid,'%s %s %s %s\n',version,ver('simulink').Version,get_param(name,'Solver'),get_param(name,'RelTol'));
    for j=[2 4]
        vals=[str2double(get_param([blocks{j} '/Synapse2'],'ksi')) str2double(get_param([blocks{j} '/Synapse3'],'ksi'))];
        assert(isequal(vals,[.4 .2*(j==4)]));
        fprintf(fid,'%s %.12g %.12g\n',blocks{j},vals);
    end
    fclose(fid);
    for j=1:5
        v=result.logsout.getElement(sprintf('port%d',j)).Values;
        writematrix([v.Time(:) v.Data(:)],sprintf('port%d-%d.csv',j,rep));
    end
end
close_system(name,0);
close_system('NeuroModelerLibrary',0);
end
