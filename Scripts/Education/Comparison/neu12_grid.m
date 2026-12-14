function key=neu12_grid(name,mode,protocol)
% Apply the same two rounded edges per pulse as NFileGenerator. The original
% Afferent1 and the two N03 controls remain connected and recorded.
parts=sscanf(mode,'Grid_%d_%d_tol');
level=parts(1)/1000; hz=parts(2);
b=protocol.batches;
if iscell(b), b=[b{:}]; end
sample=b([b.input_level]==level);
assert(isscalar(sample) && ismember(hz,sample.hz));
edges=round(sample.fronts_s*hz)/hz;
assert(all(diff(edges)>0) && mod(numel(edges),2)==0);
key='RecordedInput';
delete_line(name,'Afferent1/1','MS_Linked/1');
add_block('built-in/Sum',[name '/' key],'Inputs',repmat('+-',1,numel(edges)/2),...
    'IconShape','rectangular','Position',[1250 50 1310 50+40*numel(edges)]);
for k=1:numel(edges)
    id=sprintf('Edge%d',k);
    add_block('built-in/Step',[name '/' id],'Time',sprintf('%.17g',edges(k)),...
              'Before','0','After','1','Position',[1030 40+40*k 1070 60+40*k]);
    add_line(name,[id '/1'],sprintf('%s/%d',key,k),'autorouting','on');
end
add_line(name,[key '/1'],'MS_Linked/1','autorouting','on');
end
