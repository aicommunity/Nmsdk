"""The actual frozen b80 reader interface; no model entry point."""
import qualified_axone_runtime as q
def arguments(data,pointer,archive,output):
    return ['--data-root',str(data),'--gate-pointer',str(pointer),'--archive-adapter',str(archive),
        '--archive-adapter-sha256',q.sha(archive),'--output',str(output)]
