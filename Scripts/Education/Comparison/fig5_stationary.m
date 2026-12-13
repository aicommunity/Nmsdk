function fig5_stationary(dest,legacy)
% DC response of the author's ion channel. No changes inside the linked block.
sdk=fileparts(fileparts(fileparts(fileparts(mfilename('fullpath')))));
cfg=jsondecode(fileread(fullfile(sdk,'Docs/Audit/Neuron-Models-Comparison/Experiments/Figure5-2015.json')));
cases=cfg.('case');
if nargin<2, legacy=false; end
if legacy, cfg.library_sid=cfg.legacy_sid; end
assert(isempty(find_system('SearchDepth',0,'Type','block_diagram')));
assert(~isfolder(dest)); mkdir(dest);
old=pwd; oldPath=path;
cleanup=onCleanup(@()restore(old,oldPath));
cd(dest);
copyfile(fullfile(sdk,'.lab','NeuroMatlab2015'),'NeuroMatlab');
addpath(fullfile(pwd,'NeuroMatlab'));
load_system(fullfile(pwd,'NeuroMatlab','NeuroModelerLibrary.mdl'));
source=Simulink.ID.getFullName(['NeuroModelerLibrary:' num2str(cfg.library_sid)]);
if legacy, assert(strcmp(get_param(source,'Name'),'Neuro Channel'));
else, assert(strcmp(get_param(source,'Name'),'Ion System')); end
disp(source)
load_system('simulink');
sys='Stationary2015';
new_system(sys);
set_param(sys,'Solver','ode15s','RelTol','1e-10','AbsTol','1e-12','MaxStep','0.001', ...
    'StopTime',num2str(cfg.duration_s,17),'ReturnWorkspaceOutputs','on','SaveTime','on');
f=fopen('applied.csv','w');
fprintf(f,'id,G_S,drive,Rm_ohm,Cm_F,link\n');
for j=1:numel(cases)
    x=40+730*floor((j-1)/11); y=45+330*mod(j-1,11);
    key=sprintf('C%03d',j);
    add_block(source,[sys '/' key],'Position',[x+275 y+10 x+415 y+210]);
    values=[cases(j).N/(cases(j).ratio*cfg.membrane_ohm),cfg.channel_drive,cfg.membrane_ohm,cfg.capacity_F];
    if ~legacy, values=[values cfg.feedback cfg.membrane_ohm]; end
    for k=1:numel(values)
        name=[key '_' num2str(k)];
        top=y+(40+15*legacy)*(k-1);
        add_block('simulink/Sources/Constant',[sys '/' name],'Value',num2str(values(k),17), ...
            'Position',[x top x+170 top+34]);
        values(k)=str2double(get_param([sys '/' name],'Value'));
        add_line(sys,[name '/1'],[key '/' num2str(k)],'autorouting','on');
    end
    sink=['Y' key];
    add_block('simulink/Sinks/To Workspace',[sys '/' sink],'VariableName',sink, ...
        'SaveFormat','Timeseries','MaxDataPoints','inf','Position',[x+505 y+90 x+635 y+132]);
    add_line(sys,[key '/1'],[sink '/1'],'autorouting','on');
    link=get_param([sys '/' key],'LinkStatus');
    assert(strcmp(link,'resolved'));
    fprintf(f,'%d,%.17g,%.17g,%.17g,%.17g,%s\n',j,values(1:4),link);
end
fclose(f);
save_system(sys);
close_system(sys,0);
load_system(sys);
f=fopen('solver.txt','w');
v=ver('simulink');
fprintf(f,'%s\n%s\n%s\n%s\n%s\n%s\n%s\n',version,v.Version,source,get_param(sys,'Solver'),...
    get_param(sys,'RelTol'),get_param(sys,'AbsTol'),get_param(sys,'MaxStep'));
fclose(f);
for rep=1:2
    simout=sim(sys);
    for j=1:numel(cases)
        s=simout.get(sprintf('YC%03d',j));
        if j==1
            t=s.Time(:); data=zeros(numel(t),numel(cases)+1); data(:,1)=t;
        end
        assert(isequal(t,s.Time(:)));
        data(:,j+1)=s.Data(:);
    end
    assert(all(isfinite(data(:))) && abs(t(end)-cfg.duration_s)<1e-12);
    f=fopen(sprintf('trace%d.csv',rep),'w');
    fprintf(f,[repmat('%.17g,',1,numel(cases)) '%.17g\n'],data');
    fclose(f);
    fprintf('Run %d, rows %d\n',rep,numel(t));
end
end
function restore(folder,oldPath)
bdclose('all'); cd(folder);path(oldPath);
end
