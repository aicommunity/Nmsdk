function slow_control(clone, folder, hz)
if nargin<3, hz=8000; end
assert(ismember(hz,[2000 4000 8000 16000 32000]));
n=hz*2/5;
step=sprintf('1/%d',hz);
% Independent reduced control for SlowComparison. No original model is edited.
load_system(fullfile(clone,'NeuroModelerLibrary.mdl'));
load_system('simulink');
old=pwd;
restore=onCleanup(@()cd(old));
cd(folder);
m='SlowComparisonControl';
assert(~bdIsLoaded(m))
new_system(m);
cleanup=onCleanup(@()close_system(m,0));
set_param(m,'StopTime','0.4','Solver','ode45','RelTol','1e-10','AbsTol','1e-12',...
    'MaxStep',step,'ReturnWorkspaceOutputs','on','SaveOutput','off');
src=dir(fullfile(folder,'1','**','PGenerator.Output.txt'));
u=readmatrix(fullfile(src.folder,src.name),'FileType','text','Delimiter',{' ','\t'},'ConsecutiveDelimitersRule','join');
u=u(1:n,2:3);
assert(max(abs(u(:,1)-(0:n-1)'/hz))<1e-12 && sum(u(:,2))==8*hz/1000);
ws=get_param(m,'ModelWorkspace');
assignin(ws,'stimulus',u);
add_block('simulink/Sources/From Workspace',[m '/Pulse'],'VariableName','stimulus','Interpolate','off',...
    'SampleTime',step,'OutputAfterFinalValue','Holding final value','Position',[20 80 120 110]);
for k=1:3
    y=80+(k-1)*150;
    mux=sprintf('pair%d',k);
    name={'Transmitter','ActiveSection','GeneratorInput'};
    eq={'(u(1)-u(2))*(200+800*u(1))',...
        '(0.5*u(1)-(1+0.5*u(1))*u(2))*(1+0.5*u(1))/0.1',...
        '(0.5*u(1)-u(2))/0.005'};
    in={'Pulse','Transmitter','ActiveSection'};
    add_block('simulink/Signal Routing/Mux',[m '/' mux],'Inputs','2','Position',[180 y 185 y+40]);
    f=sprintf('rate%d',k);
    add_block('simulink/User-Defined Functions/Fcn',[m '/' f],'Expr',eq{k},'Position',[235 y 525 y+40]);
    add_block('simulink/Continuous/Integrator',[m '/' name{k}],'InitialCondition','0','Position',[600 y 640 y+40]);
    add_line(m,[in{k} '/1'],[mux '/1'],'autorouting','on');
    add_line(m,[mux '/1'],[f '/1']);
    add_line(m,[f '/1'],[name{k} '/1']);
    add_line(m,[name{k} '/1'],[mux '/2'],'autorouting','on');
    add_block('simulink/Sinks/To Workspace',[m '/log' num2str(k)],'VariableName',name{k},...
        'SampleTime',step,'SaveFormat','Timeseries','Position',[730 y 860 y+40]);
    add_line(m,[name{k} '/1'],['log' num2str(k) '/1']);
end
save_system(m,fullfile(folder,[m '.slx']));
print(['-s' m],'-dpng','-r100',fullfile(folder,'Control.png'));
for rep=1:2
    simout=sim(m);
    t=simout.Transmitter.Time;
    a=[t simout.Transmitter.Data(:) simout.ActiveSection.Data(:)/2 simout.GeneratorInput.Data(:)];
    assert(numel(t)==n+1 && all(isfinite(a),'all'));
    if rep==1, first=a; else, assert(isequal(first,a)); end
    writematrix(a,fullfile(folder,sprintf('control%d.csv',rep)));
end
disp(version);disp(ver('simulink'));disp(get_param(m,'Solver'));
end
