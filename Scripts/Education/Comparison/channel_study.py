"""Separate changes to classification, native reset and live setters on one source tree."""
from channel_timing import base,Path,sha
from synapse_timing import sdk,store
from parallel_parents import write,git,read
import subprocess,re

source='820a912298d5600aa9cb94b5cdf0c8cfb40129fd'
path='Core/NPulseSynChannel.cpp'
def variants():
    src=subprocess.check_output(['git','--no-lazy-fetch','-C',str(sdk),'show',source+':'+path])
    data={'Current':src}
    assert src.count(b'ChannelInputs.GetItem(n)->GetOwner();')==2
    src=src.replace(b'UEPtr<UContainer> item=ChannelInputs.GetItem(n)->GetOwner();',
                    b'auto *item=ChannelInputs.GetItem(n);')
    src=src.replace(b'SynapseInputFlagsList.resize(',b'SynapseInputFlagsList.assign(')
    src,n=re.subn(rb'dynamic_pointer_cast<(\w+)>\(item\)',rb'dynamic_cast<\1*>(item)',src)
    assert n==4,n
    data['Source']=src
    anchor=b' if(!NPulseChannel::AReset())\n  return false;'
    assert src.count(anchor)==2
    src=src.replace(anchor,anchor+b'''\n VSecretionTC=SecretionTC*TimeStep;
 VDissociationTC=DissociationTC*TimeStep;
 NumConnectedSynapsis=0;''')
    src=src.replace(b'SynapseInputFlagsList.assign(ChannelInputs->size(),true);',
                    b'PreOutput->assign(PreOutput->size(),0.);\n syn_output=0.;\n SynapseInputFlagsList.assign(ChannelInputs->size(),true);')
    data['Reset']=src
    for name in (b'SecretionTC',b'DissociationTC'):
        pat=rb'(bool \w+::Set'+name+rb'\(const double &value\)\s*\{[^}]*?)Ready=false;'
        src,n=re.subn(pat,rb'\1if(TimeStep!=0) V'+name+b'=value*TimeStep;',src)
        assert n==2
    data['Parallel']=src
    rows=[]
    for mode,body in data.items():
        dest=base/mode/'NPulseSynChannel.cpp'
        dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists():assert dest.read_bytes()==body
        else:dest.write_bytes(body)
        rows.append([mode,source,sha(body)])
    write('Channels-Sources','mode base file_sha256',rows)
if __name__=='__main__':variants()
