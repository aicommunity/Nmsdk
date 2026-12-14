function export_runs(varargin)
% Read only the saved batch results. No models are simulated here.
for j=1:nargin
    [ok,attr]=fileattrib(varargin{j}); assert(ok);
    base=attr.Name;
    env=load(fullfile(base,'environment.mat'));
    versions=struct2table(env.versionInfo);
    writetable(versions,fullfile(base,'versions.csv'));
    files=dir(fullfile(base,'*','*','run.mat'));
    for k=1:numel(files)
        dirName=files(k).folder;
        info=load(fullfile(dirName,'run.mat'),'result','changes','rate','mode','repetition');
        s=info.result.solverSettings;
        % Keep the actual solver metadata to detect a reverted SimInput override.
        meta=info.result.metadata.ModelInfo;
        if isfield(meta,'SolverInfo')
            solver=meta.SolverInfo;
        else
            solver=struct();
            fields=fieldnames(meta);
            for u=1:numel(fields)
                if ~isempty(regexpi(fields{u},'solver|step|tolerance','once'))
                    solver.(fields{u})=meta.(fields{u});
                end
            end
        end
        save(fullfile(dirName,'solver.mat'),'solver');
        effective=info.result.effectiveMasks;
        for i=1:size(effective,1)
            effective{i,1}=regexprep(effective{i,1},'[\r\n]+',' ');
            effective{i,3}=regexprep(effective{i,3},'[\r\n]+',' ');
            val=effective{i,4};
            if isnumeric(val) || islogical(val)
                effective{i,4}=mat2str(val,17);
            elseif ischar(val) || isstring(val)
                effective{i,4}=regexprep(char(val),'[\r\n]+',' ');
            else
                effective{i,4}=class(val);
            end
        end
        writecell([{'Block','Mask','Expression','Value'};effective],fullfile(dirName,'masks.csv'));
        changes=info.changes;
        if ~isempty(changes)
            changes(:,1)=regexprep(changes(:,1),'[\r\n]+',' ');
        end
        writecell([{'Block','Property','Setting'};changes],fullfile(dirName,'treatment.csv'));
        writecell({'Version','Mode','Hz','Repeat','Solver','FixedStep','RelTol','Metadata'; ...
            version,info.mode{1},info.rate,info.repetition,s.Solver,s.FixedStep,s.RelTol,jsonencode(solver)}, ...
            fullfile(dirName,'settings.csv'));
        fprintf('SUMMARY %s %s\n',dirName,s.Solver);
    end
end
end
