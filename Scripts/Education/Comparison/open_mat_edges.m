function open_mat_edges(base,output)
% Recover the IEEE double values recorded by Simulink, before CSV formatting.
% Both repetitions must agree on every sample, including non-switching samples.
assert(~isfile(output),'Choose a fresh output file');
records=cell(1,6);
for n=1:2
    folder=fullfile(base,'016',sprintf('B_T350_open_long_0_%d',n));
    src=load(fullfile(folder,'run.mat'),'result');
    logs=src.result.logsout;
    assert(logs.numElements==6 && str2double(src.result.solverSettings.RelTol)==1e-11);
    for k=1:6
        e=logs.getElement(k);
        v=e.Values;
        t=v.Time(:);
        y=double(v.Data(:));
        assert(isa(t,'double') && numel(t)==numel(y) && all(isfinite(t)) && all(diff(t)>=0));
        assert(all(y==0 | y==1) && y(1)==0);
        timeBits=typecast(t,'uint64');
        if n==1
            records{k}=struct('name',e.Name,'bits',timeBits,'levels',y);
        else
            a=records{k};
            assert(strcmp(a.name,e.Name) && isequal(a.bits,timeBits) && isequal(a.levels,y));
        end
    end
end
fid=fopen(output,'wt');
assert(fid>=0);
cleanup=onCleanup(@() fclose(fid));
fprintf(fid,'signal,samples,index,level,time_s,bits\n');
for k=1:6
    r=records{k};
    t=typecast(r.bits,'double');
    idx=find(diff(r.levels)~=0)+1;
    fprintf('%s %d samples %d edges\n',r.name,numel(t),numel(idx));
    for j=idx(:)'
        fprintf(fid,'%s,%d,%d,%d,%.17g,%s\n',r.name,numel(t),j,r.levels(j),t(j),num2hex(t(j)));
    end
end
end
