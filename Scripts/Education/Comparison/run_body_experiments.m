function run_body_experiments(dest)
% Extra observations for the comparison map. Use a fresh MATLAB batch session.
sdk = fileparts(fileparts(fileparts(fileparts(mfilename('fullpath')))));
src = fullfile(sdk,'.lab','NeuroMatlab');
if nargin == 0
    dest = fullfile(sdk,'.lab',['body-' datestr(now,'yyyymmdd-HHMMSS')]);
end
assert(~isfolder(dest) && ~isfile(dest),'Output already exists');
assert(isfile(fullfile(src,'NeuroModelerLibrary.mdl')));
mkdir(dest);
[ok,attr] = fileattrib(dest);
assert(ok);
dest = attr.Name;
oldPath = path;
oldConfig = Simulink.fileGenControl('getConfig');
restore = onCleanup(@()path(oldPath));
% Validate the original folders before starting any calculation.
Simulink.fileGenControl('setConfig','config',oldConfig);
names = {'NeuroModelerLibrary','SimpleNeuronTest','NeuronSizeActivity',...
    'PresynapticInhibition','FFCharacteristic','FFCharacteristicBySize',...
    'Experiment_for_article','Paper2022'};
assert(~any(cellfun(@bdIsLoaded,names)),'Use a fresh batch session');
for e = [7 9]
    n01_body(src,fullfile(dest,sprintf('n01-body-e%d',e)),e);
    close_system('NeuroModelerLibrary',0);
end
snapshot = fullfile(dest,'source');
mkdir(snapshot);
copyfile(fullfile(src,'NeuroModelerLibrary.mdl'),snapshot);
folder = 'N02 Typical neuron model activity tests';
copyfile(fullfile(src,folder),fullfile(snapshot,folder));
folder = fullfile('Experiments','Neuroinfo21Msk');
mkdir(fullfile(snapshot,'Experiments'));
copyfile(fullfile(src,folder),fullfile(snapshot,folder));
for e = [7 9 11]
    output = fullfile(dest,sprintf('n02-body-e%d',e));
    if e == 7
        n02_body(snapshot,output);
    else
        n02_body(snapshot,output,e);
    end
    close_system('NeuroModelerLibrary',0);
end
design = fullfile(sdk,'Docs','Audit','Neuron-Models-Comparison','Experiments','Table2022.json');
table2022(snapshot,fullfile(dest,'table2022'),design);
if bdIsLoaded('Experiment_for_article'), close_system('Experiment_for_article',0); end
close_system('NeuroModelerLibrary',0);
assert(~any(cellfun(@bdIsLoaded,names)));
Simulink.fileGenControl('setConfig','config',oldConfig);
fprintf('Body observations complete in %s\n',dest);
end
