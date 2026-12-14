function [name,blocks,changes]=paper2022(original)
% Build an independent, explicitly labelled derivative of the loaded SLX.
% Keep every integrator, relay, channel and synapse from the author's library.
assert(bdIsLoaded('NeuroModelerLibrary') && bdIsLoaded(original));
name='Paper2022';
new_system(name);
cs=copy(getActiveConfigSet(original));
set_param(cs,'Name','FromArticle');
attachConfigSet(name,cs);
setActiveConfigSet(name,'FromArticle');
set_param(name,'StopTime','0.6');
root=find_system(original,'SearchDepth',1,'Type','Block');
labels=cellfun(@(s)regexprep(get_param(s,'Name'),'\s+',' '),root,'UniformOutput',false);
blocks={};changes=cell(0,3);
% One measured 1 ms pulse at t=0.1 for the common response window.
% In the SLX the strict window inequality excludes t=0.1 exactly
% on fixed grids. A discrete source holds all samples of the full pulse.
stim=[name '/Stimulus'];
load_system('simulink');
add_block('simulink/Sources/Pulse Generator',stim,'PulseType','Sample based', ...
    'SampleTime','0.001','Period','1000','PulseWidth','1','PhaseDelay','100', ...
    'Amplitude','1','Position',[30 60 160 120]);
blocks{end+1}=stim;
changes(end+1,:)={stim,'Pulse','100 to 101 ms, unit height'};
late=[name '/Distal'];
add_block(stim,late,'PhaseDelay','500','Position',[30 720 160 780]);
blocks{end+1}=late;
changes(end+1,:)={late,'Pulse','500 to 501 ms, unit height'};
% Figure 5. Copy the first arm including the 0.3 gain, as well as a control
% with gain 1. This keeps the two inputs to IaF and CSNM distinct.
copyTop('CSNM Synapse','Synapse',240,60);
wire('Stimulus/1','Synapse/1');
copyTop('IaF Neuron','IaF',500,30);
wire('Synapse/1','IaF/1');
terminate('IaF',1,710,45);
for k=1:2
    suffix=num2str(k); y=100+210*(k-1);
    copyTop('Gain2',['Gain' suffix],460,y);
    copyTop('C7',['Bias' suffix],920,y+100);
    copyTop('C8',['Neg' suffix],460,y+70);
    copyTop('C9',['Pos' suffix],460,y+140);
    copyTop('CSNM Compartment',['Compartment' suffix],680,y);
    copyTop('Sum3',['Sum' suffix],910,y);
    copyTop('CSNM LTZone',['Zone' suffix],1120,y);
    if k==2
        set_param([name '/Gain2'],'Gain','1');
        changes(end+1,:)={[name '/Gain2'],'Gain','1'}; %#ok<AGROW>
    end
    wire('Synapse/1',['Gain' suffix '/1']);
    wire(['Gain' suffix '/1'],['Compartment' suffix '/1']);
    wire(['Neg' suffix '/1'],['Compartment' suffix '/2']);
    wire(['Pos' suffix '/1'],['Compartment' suffix '/4']);
    wire(['Zone' suffix '/3'],['Compartment' suffix '/3']);
    for j=1:2
        wire(['Compartment' suffix '/' num2str(j)],['Sum' suffix '/' num2str(j)]);
    end
    wire(['Sum' suffix '/1'],['Zone' suffix '/1']);
    wire(['Bias' suffix '/1'],['Zone' suffix '/2']);
    terminate(['Zone' suffix],2,1350,y+20);
end
for n=1:4
    for d=0:3
        template=sprintf('CSNM%dx%d',min(n,2),d);
        cellCopy(template,sprintf('Fig6_S%dD%d',n,d),n,1,10,n,1+d,n,false);
        if n<=2
            cellCopy(template,sprintf('Fig8_S%dD%d',n,d),n,1,-.055,n,1+d,4+n,false);
            if n==2
                cellCopy(template,sprintf('Sum_S%dD%d',n,d),n,1,-.055,1,1+d,7,false);
            end
        end
    end
end
for k=1:10
    cellCopy(sprintf('CSNM1x4-S%d',k),sprintf('Fig7_Syn%d',k),1,k,10,1,5+mod(k-1,2),ceil(k/2),false);
end
cellCopy('CSNM1x0','Ksi_S1D0',1,1,10,1,5,6,true);
cellCopy('CSNM1x0','KsiRelay_S1D0',1,1,-.055,1,6,6,true);
% Negative control for the actual input port of the saved 2x2 cell.
cellCopy('CSNM2x2','Near_S2D2',2,1,-.055,2,5,7,false);
cellCopy('CSNM2x2','NearSum_S2D2',2,1,-.055,1,6,7,false);
blocks=blocks(:);
save_system(name,fullfile(pwd,[name '.slx']));

    function path=lookup(label)
        pos=find(strcmp(labels,label));
        assert(isscalar(pos),'Expected one source for %s',label);
        path=root{pos};
    end
    function copyTop(label,new,x,y)
        dest=[name '/' new];
        add_block(lookup(label),dest,'Position',[x y x+145 y+45]);
        blocks{end+1}=dest;
    end
    function wire(a,b)
        add_line(name,a,b,'autorouting','on');
    end
    function terminate(label,port,x,y)
        t=[label 'End'];
        add_block('built-in/Terminator',[name '/' t],'Position',[x y x+20 y+20]);
        wire([label '/' num2str(port)],[t '/1']);
    end
    function cellCopy(template,label,ns,numInput,threshold,divisor,col,row,ksi)
        dest=[name '/' label]; x0=240+col*325; y0=450+row*225;
        add_block(lookup(template),dest,'Position',[x0 y0 x0+180 y0+160]);
        zone=[dest '/CSNM LTZone'];
        blocks{end+1}=zone;
        set_param(zone,'NM',num2str(divisor),'T',num2str(threshold));
        changes(end+1,:)={dest,'Template',template};
        changes(end+1,:)={zone,'NM',num2str(divisor)};
        changes(end+1,:)={zone,'T',num2str(threshold)};
        if ksi
            syn=[dest '/CSNM Synapse'];
            set_param(syn,'UseKsi','on');
            changes(end+1,:)={syn,'UseKsi','on'};
            blocks{end+1}=syn;
        end
        if ns>2
            % Replicate the unstimulated second soma, including its two
            % reversal sources and the common return. It has no synaptic drive.
            ph=get_param(zone,'PortHandles');
            sumH=get_param(get_param(ph.Inport(1),'Line'),'SrcBlockHandle');
            sumP=get_param(sumH,'PortHandles');
            assert(numel(sumP.Inport)==4);
            old=get_param(get_param(sumP.Inport(3),'Line'),'SrcBlockHandle');
            oldP=get_param(old,'PortHandles');
            assert(numel(oldP.Inport)==5 && numel(oldP.Outport)==2);
            set_param(sumH,'Inputs',repmat('+',1,2*ns));
            sumP=get_param(sumH,'PortHandles');
            for a=3:ns
                cp=[dest '/Soma' num2str(a)];
                y1=1200+180*(a-3);
                add_block(getfullname(old),cp,'Position',[450 y1 610 y1+125]);
                ports=get_param(cp,'PortHandles');
                for p=[2 3 4]
                    sourcePort=get_param(get_param(oldP.Inport(p),'Line'),'SrcPortHandle');
                    add_line(dest,sourcePort,ports.Inport(p),'autorouting','on');
                end
                for p=1:2
                    add_line(dest,ports.Outport(p),sumP.Inport(2*a-2+p),'autorouting','on');
                end
                changes(end+1,:)={cp,'CopyOf',getfullname(old)};
            end
        end
        stimulated=1:numInput;
        if strcmp(template,'CSNM2x2') && ~startsWith(label,'Near')
            % In this one template, port 1 drives the proximal section.
            % Stimulate5 -> Synapse8 -> Compartment4 is the distal input.
            assert(strcmp(get_param([dest '/Stimulate5'],'Port'),'3'));
            stimulated=3;
        end
        for p=stimulated
            wire('Distal/1',[label '/' num2str(p)]);
            changes(end+1,:)={dest,'StimulatedPort',num2str(p)};
        end
        terminate(label,3,x0+235,y0+135);
    end
end
