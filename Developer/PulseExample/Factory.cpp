// Some test consoles reuse the application sources without enabling the example.
#ifdef NMSDK_DEVELOPER_EXAMPLE
#include "Factory.h"
#include "DeveloperLibrary.h"

namespace {
NMSDK::DeveloperLibrary instance;
}

RDK::ULibrary& LocalCourse::library()
{
    return instance;
}
#endif
