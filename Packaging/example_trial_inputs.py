"""Historical test inputs shared by the example media and web profile checks."""

# From Packaging/Inputs.json and Scripts/Distribution/public_inputs.json at
# d1d784d92415b1422f26a16b3de56531b46eb1f4, before the two Watch corrections.
# Each tuple records the size and SHA-256 on the media, then the LF source SHA-256.
TRIAL_EXAMPLES = {
    'Bin/Configs/NeuronLab/catalog.json': (
        787221, 'fd26131b6cecf0e219e10e169e132f94efa6c0e7efcaec4905cc7057fa11cefd',
        '067806818e0c88b48ec6e0c9d5eeb7367bd372b031f0db93fdad94d9682e0eee'),
    'Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableModelTest/Interface.xml': (
        6163, 'd50db2bcecb3c11f1598042588b2558d0639105701c0bd42eeb2600452e949d4',
        '016d78b35364ff86522a552420d89f5694372030a2cce4e2932cbf1cb18fd031'),
    'Bin/Configs/SpikeSamples/NM-Neurons/CableModel/CableModelTest/README.md': (
        3196, 'e4ff05ca63fdd013cd7ff88f378b5efa9017d3a9909c9ef9651c30e878f060d5',
        '7853677518fec81d05cf505779dde33bc79129ca433b060fe3bc6adb55851d8a'),
    'Bin/Configs/StructuralTraining/Catalog/catalog.json': (
        853199, '94cf2d335977f40a8e907a05a4044b15b681d7258331266316bd4ae610c638db',
        '922531b7cf570b3a7da8642a9c09b3b3587e5730edaf609d2b71dead9199a48e'),
    'Bin/Configs/StructuralTraining/PCAReplay/Interface.xml': (
        5638, 'e42e86d446c7588cc4f433b9f65ef808ba3596d16ba2c21f1cd0d59e0f853641',
        '761d439af54d0980af8879b7c253309079dde2530ee6b144197ab9dfe18bf825'),
    'Bin/Configs/StructuralTraining/PCAReplay/README.md': (
        1788, '8e2eac1fbc71520016306afd8591fbd9fc72b83f8376bd03b676082237405e2e',
        '221d92574f328de4a9b4f1f55119ce3de2379bab1061175b2500de372b26498c'),
}
