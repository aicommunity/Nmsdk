# Copy only a companion runtime from the selected installation. No PATH lookup.
get_filename_component(library_dir "${LINKED_ZLIB}" DIRECTORY)
get_filename_component(prefix "${library_dir}" DIRECTORY)
get_filename_component(stem "${LINKED_ZLIB}" NAME_WE)
get_filename_component(extension "${LINKED_ZLIB}" EXT)
if(extension STREQUAL ".dll")
    set(runtime "${LINKED_ZLIB}")
elseif(EXISTS "${prefix}/bin/${stem}.dll")
    set(runtime "${prefix}/bin/${stem}.dll")
elseif(stem STREQUAL "zlib" AND EXISTS "${prefix}/bin/zlib1.dll")
    set(runtime "${prefix}/bin/zlib1.dll")
else()
    # Static builds do not have a companion DLL.
    return()
endif()
execute_process(COMMAND "${CMAKE_COMMAND}" -E copy_if_different "${runtime}" "${PORTAL_DIR}"
                COMMAND_ERROR_IS_FATAL ANY)
