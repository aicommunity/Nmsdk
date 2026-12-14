function blocks=n03_multistate(name,mode)
% Compare the actual linked block and capacity controls on the same N03 input.
assert(strcmp(name,'PulseNeuronMembraneCapacityTest'));
source='NeuroModelerLibrary/Multistate Cells/Multistate Membrane Cell';
gen=get_param([name '/Two-output' newline 'Pulse Generator'],'PortHandles');
labels={'Linked','Body100','Both100','Both10','Dend100'};
capacities=[1 1;100 1;100 100;100 10;1 100]; % body, both dendritic sections in nF
blocks={};
loop=strcmp(mode,'^MS_loop_tol$');
if loop, labels{2}='ReturnOff'; capacities(2,:)=[1 1]; end
for k=1:1+4*strcmp(mode,'^MS_grid_tol$')+loop
    b=[name '/MS_' labels{k}];
    y=600+230*k;
    add_block(source,b,'Position',[500 y 680 y+150]);
    assert(strcmp(get_param(b,'LinkStatus'),'resolved'));
    ph=get_param(b,'PortHandles');
    add_line(name,gen.Outport(1),ph.Inport(1),'autorouting','on');
    % Match the unconnected arresting input of both original cells.
    assert(get_param(ph.Inport(2),'Line')==-1);
    for j=[1 3]
        sink=sprintf('%s/T%d_%d',name,k,j);
        add_block('built-in/Terminator',sink,'Position',[810 y+40*j 830 y+40*j+20]);
        target=get_param(sink,'PortHandles');
        add_line(name,ph.Outport(j),target.Inport(1),'autorouting','on');
    end
    dend=[b '/Multistate Membrane'];
    if k>1
        set_param(b,'LinkStatus','inactive');
        set_param(dend,'LinkStatus','inactive');
        if loop
            % Cut just the two contributions from section 2 back to section 1.
            % Leave the branches to the output averages intact.
            for port=1:2
                dst=sprintf('Sum%d/%d',7+port,port);
                src=sprintf('Simple Membrane1/%d',3-port);
                zero=sprintf('Zero%d',port);
                delete_line(dend,src,dst);
                add_block('built-in/Ground',[dend '/' zero],'Position',[10 450+port*50 30 470+port*50]);
                add_line(dend,[zero '/1'],dst,'autorouting','on');
            end
        end
    end
    parts={[b '/Simple Membrane'],[dend '/Simple Membrane'],[dend '/Simple Membrane1']};
    for j=1:3
        m=parts{j};
        assert(str2double(get_param(m,'ARm'))==1e7 && str2double(get_param(m,'ERm'))==1e7);
        for key={'ACm','ECm'}
            assert(str2double(get_param(m,key{1}))==1e-9);
            c=capacities(k,1+(j>1));
            if c~=1, set_param(m,key{1},sprintf('%de-9',c)); end
        end
    end
    blocks=[blocks;parts(:);{[b '/Synapse'];[b '/Synapse1'];[b '/LTZone']}]; %#ok<AGROW>
end
end
