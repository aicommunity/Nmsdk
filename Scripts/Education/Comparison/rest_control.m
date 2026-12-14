function rest_control(clone,folder)
% Independent continuous control. Only the external stimulus is prescribed.
load_system(fullfile(clone,'NeuroModelerLibrary.mdl'));
load_system('simulink');
assert(~isfolder(folder))
mkdir(folder)
old=pwd;
restore=onCleanup(@()cd(old));
cd(folder);
m='RestingChannelControl';
assert(~bdIsLoaded(m))
new_system(m);
cleanup=onCleanup(@()close_system(m,0));
set_param(m,'StopTime','0.2','Solver','ode45','ReturnWorkspaceOutputs','on',...
    'SaveOutput','off','MaxStep','0.00003125');
add_block('simulink/Sources/Pulse Generator',[m '/Pulse'],'Amplitude','1','Period','0.04',...
    'PhaseDelay','0.1','PulseWidth','2.5','Position',[30 30 85 65]);
add_block('simulink/Signal Routing/Mux',[m '/States'],'Inputs','8','Position',[180 30 185 530]);
add_line(m,'Pulse/1','States/1','autorouting','on');
names={'Transmitter','Exc1','Inh1','Exc2','Inh2','Potential'};
for k=1:6
    y=80*k;
    f=sprintf('Rate%d',k);
    add_block('simulink/User-Defined Functions/Fcn',[m '/' f],'Expr','0','ShowName','off',...
        'Position',[280 y 420 y+35]);
    add_block('simulink/Continuous/Integrator',[m '/' names{k}],'InitialCondition','0',...
        'Position',[510 y 545 y+35]);
    add_line(m,'States/1',[f '/1'],'autorouting','on');
    add_line(m,[f '/1'],[names{k} '/1'],'autorouting','on');
    add_line(m,[names{k} '/1'],sprintf('States/%d',k+1),'autorouting','on');
end
add_block('simulink/Discontinuities/Relay',[m '/Feedback'],'OnSwitchValue','0.003',...
    'OffSwitchValue','0','OnOutputValue','2','OffOutputValue','0','Position',[670 480 725 515]);
add_line(m,'Potential/1','Feedback/1','autorouting','on');
add_line(m,'Feedback/1','States/8','autorouting','on');
add_block('simulink/Sinks/To Workspace',[m '/Record'],'VariableName','record',...
    'SaveFormat','Timeseries','Position',[270 10 415 45]);
add_line(m,'States/1','Record/1','autorouting','on');
% R in 10 MOhm, C=10 nF, normalized synaptic conductance rho/2.
set_param([m '/Rate1'],'Expr','(u(1)-u(2))*(200+800*u(1))');
set_param([m '/Rate6'],'Expr','((u(3)+u(4)+u(5)+u(6))/2-u(7))*200');
for r=[5 10 20]
    for k=2:5
        s=2*mod(k,2)-1;
        v=sprintf('u(%d)',k+1);
        R=sprintf('(1+(%.1f)*(u(8)==0)*(%d*%s<1))',r/10-1,s,v);
        factor='1';
        if k==2, factor=['(1+u(2)*0.5*' R ')']; end
        expr=sprintf('(%d-u(8)-%s*%s)*%s*10/%s',s,factor,v,factor,R);
        set_param([m sprintf('/Rate%d',k)],'Expr',expr);
    end
    for tol=[8 10]
        set_param(m,'RelTol',sprintf('1e-%d',tol),'AbsTol',sprintf('1e-%d',tol+2));
        for rep=1:2
            result=sim(m);
            t=result.record.Time;
            a=[t result.record.Data];
            assert(size(a,2)==9 && all(isfinite(a),'all'));
            if rep==1, first=a; else, assert(isequal(first,a)); end
            writematrix(a,sprintf('R%d-T%d-%d.csv',r,tol,rep))
            disp([r tol rep numel(t) sum(diff(a(:,9))~=0)])
        end
    end
end
disp(version);disp(ver('simulink'));
end
