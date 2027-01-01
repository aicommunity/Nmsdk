#pragma once

namespace RDK { class ULibrary; }

namespace LocalCourse {
// The application borrows the library for the lifetime of the process.
RDK::ULibrary& library();
}
