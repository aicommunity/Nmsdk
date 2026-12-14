function return_mat_edges(base,output)
% Extract relay transitions from the recorded Simulink dataset before CSV rounding.
assert(~isfile(output) && ~bdIsLoaded('NeuroModelerLibrary'));
fid=fopen(output,'wt'); assert(fid>=0);
cleanup=onCleanup(@() fclose(fid));
fprintf(fid,'batch,signal,samples,index,level,time_s,bits\n');
for batch={'oldlong','newlong','n05precision'}
    key=batch{1};
    path=fullfile(base,key);
    library=fullfile(path,'NeuroMatlab','NeuroModelerLibrary.mdl');
    if ~isfile(library)
        % Archived MAT runs can use the complete corresponding research clone.
        sdk=fileparts(fileparts(fileparts(fileparts(mfilename('fullpath')))));
        tree='NeuroMatlab';
        if strcmp(key,'oldlong'), tree='NeuroMatlab2015'; end
        library=fullfile(sdk,'.lab',tree,'NeuroModelerLibrary.mdl');
    end
    load_system(library);
    assert(bdIsLoaded('NeuroModelerLibrary'));
    closeLibrary=onCleanup(@() close_system('NeuroModelerLibrary',0));
    fprintf('LIBRARY %s\n',get_param('NeuroModelerLibrary','FileName'));
    model='016'; tol=1e-7;
    if strcmp(key,'oldlong'), model='216'; end
    if strcmp(key,'n05precision'), tol=1e-9; end
    ports=readtable(fullfile(path,model,'ports.csv'),'TextType','string');
    records=struct;
    for n=1:2
        f=fullfile(path,model,sprintf('B_50_long_0_%d',n),'run.mat');
        src=load(f,'result');
        logs=src.result.logsout;
        assert(str2double(src.result.solverSettings.RelTol)==tol && strcmp(src.result.solverSettings.Solver,'ode45'));
        count=0;
        for i=1:logs.numElements
            e=logs.getElement(i);
            p=ports(ports.key==e.Name,:);
            assert(height(p)==1);
            if p.port~=1 || contains(p.block,'Mux'), continue; end
            t=e.Values.Time(:); y=double(e.Values.Data(:));
            assert(isa(t,'double') && numel(t)==numel(y) && all(isfinite(t)) && all(diff(t)>=0));
            assert(all(y==0 | y==1) && y(1)==0 && t(end)==14.5);
            count=count+1;
            bits=typecast(t,'uint64');
            if n==1
                records.(e.Name)=struct('bits',bits,'levels',y);
            else
                a=records.(e.Name);
                assert(isequal(a.bits,bits) && isequal(a.levels,y));
                idx=find(diff(y)~=0)+1;
                fprintf('%s %s %d samples %d edges\n',key,e.Name,numel(t),numel(idx));
                for j=idx(:)'
                    fprintf(fid,'%s,%s,%d,%d,%d,%.17g,%s\n',key,e.Name,numel(t),j,y(j),t(j),num2hex(t(j)));
                end
            end
        end
        assert(count==5);
    end
    clear closeLibrary
end
end
