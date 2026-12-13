function ion_library(clone,folder)
% Characterize the original library block without modifying the library.
load_system(fullfile(clone,'NeuroModelerLibrary.mdl'));
source='NeuroModelerLibrary/Neuron Elements/Ion System';
load_system('simulink');
assert(~isfolder(folder))
mkdir(folder)
old=pwd;
restore=onCleanup(@()cd(old));
cd(folder);
m='OriginalIonControl';
assert(~bdIsLoaded(m))
new_system(m);
cleanup=onCleanup(@()close_system(m,0));
set_param(m,'StopTime','0.02','Solver','ode45','ReturnWorkspaceOutputs','on',...
    'SaveOutput','off','MaxStep','0.00005','RelTol','1e-10','AbsTol','1e-12');
labels={'Synapse','Channel','Rm','Cm','Feedback','RFm'};
for j=1:6
    assert(str2double(get_param([source '/' labels{j}],'Port'))==j)
end
criterion=get_param([source '/S2'],'Criteria');
threshold=str2double(get_param([source '/S2'],'Threshold'));
disp(criterion);disp(threshold);
assert(strcmp(criterion,'u2 > Threshold') && isfinite(threshold))
rows=[];
k=0;
for g=[0 5e-8]
    for fb=unique([-2 -.001 -.0005 0 .0005 .001 .01 .5 2 threshold threshold-1e-6 threshold+1e-6])
        k=k+1;
        name=sprintf('Ion%d',k);
        y=300*k;
        add_block(source,[m '/' name],'Position',[300 y 480 y+210]);
        assert(strcmp(get_param([m '/' name],'ReferenceBlock'),source))
        values=[g -1 1e7 1e-9 fb 3e6];
        rows(k,:)=[values threshold];
        for j=1:6
            tag=[name labels{j}];
            top=y+35*(j-1);
            add_block('simulink/Sources/Constant',[m '/' tag],'Value',sprintf('%.17g',values(j)),...
                'Position',[60 top 160 top+20],'ShowName','off');
            add_line(m,[tag '/1'],sprintf('%s/%d',name,j),'autorouting','on');
        end
        add_block('simulink/Sinks/To Workspace',[m '/' name 'Log'],'VariableName',name,...
            'SaveFormat','Timeseries','Position',[580 y+90 700 y+120]);
        add_line(m,[name '/1'],[name 'Log/1'],'autorouting','on');
    end
end
writematrix(rows,'params.csv');
for rep=1:2
    simout=sim(m);
    for j=1:k
        item=simout.get(sprintf('Ion%d',j));
        a=[item.Time item.Data(:)];
        assert(all(isfinite(a),'all'));
        if rep==1, first{j}=a; else, assert(isequal(first{j},a)); end
        writematrix(a,sprintf('Ion%d-%d.csv',j,rep));
    end
end
disp(k);disp(version);disp(ver('simulink'));
end
