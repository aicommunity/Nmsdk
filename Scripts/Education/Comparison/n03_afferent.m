function n03_afferent(name)
% Isolate the neural part of NEU-12 figure 5. No assumed plant dynamics.
assert(strcmp(name,'PulseNeuronMembraneCapacityTest'));
delete_line(name,'Manual Switch/1','Afferent1/1');
add_block('built-in/Step',[name '/StartError'],'Time','0.2','Before','0','After','0.1','Position',[40 600 80 630]);
add_block('built-in/Step',[name '/EndError'],'Time','1.2','Before','0','After','0.1','Position',[40 680 80 710]);
add_block('built-in/Sum',[name '/ErrorSignal'],'Inputs','+-','Position',[190 610 230 700]);
add_line(name,'StartError/1','ErrorSignal/1','autorouting','on');
add_line(name,'EndError/1','ErrorSignal/2','autorouting','on');
add_line(name,'ErrorSignal/1','Afferent1/1','autorouting','on');
for label={'Simple Cell MembraneCap','Simple Cell MembraneCap[2]','MS_Linked'}
    dst=[label{1} '/1'];
    delete_line(name,['Two-output' newline 'Pulse Generator/1'],dst);
    add_line(name,'Afferent1/1',dst,'autorouting','on');
    p=get_param([name '/' label{1}],'PortHandles');
    assert(get_param(p.Inport(2),'Line')==-1);
    line=get_param(p.Inport(1),'Line');
    assert(strcmp(get_param(get_param(line,'SrcBlockHandle'),'Name'),'Afferent1'));
end
end
