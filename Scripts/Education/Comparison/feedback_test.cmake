# Research build only. Substitute a generated translation unit in the build tree.
if(CMAKE_CURRENT_SOURCE_DIR STREQUAL CMAKE_SOURCE_DIR AND NOT DEFINED feedback_scheduled)
 set(feedback_scheduled ON)
 function(use_feedback_source)
  set(t Nmsdk-PulseLib.core)
  set(src "${CMAKE_SOURCE_DIR}/Libraries/Nmsdk-PulseLib/Core/NPulseChannel.cpp")
  set(copy "${CMAKE_BINARY_DIR}/DirectFeedback.cpp")
  file(READ "${src}" body)
  string(REPLACE "\r\n" "\n" body "${body}")
  set(old " if(membrane)\n  channel_input-=membrane->Feedback;")
  set(new [=[ double observed=0.;
 if(membrane) {
  auto &signal=membrane->InputFeedbackSignal;
  for(int j=0;j<signal->GetRows();++j)
   for(int i=0;i<signal->GetCols();++i)
    observed+=(*signal)(j,i);
  observed*=membrane->FeedbackGain.GetData();
  channel_input-=observed;
 }]=])
  string(REPLACE "${old}" "${new}" body "${body}")
  string(REPLACE "fabs(membrane->Feedback)" "fabs(observed)" body "${body}")
  if(body MATCHES "membrane->Feedback[^G]" OR NOT body MATCHES "channel_input-=observed" OR NOT body MATCHES "fabs[(]observed[)]")
   message(FATAL_ERROR "Unexpected NPulseChannel source")
  endif()
  file(WRITE "${copy}" "${body}")
  set_source_files_properties("${src}" TARGET_DIRECTORY ${t} PROPERTIES HEADER_FILE_ONLY TRUE)
  target_sources(${t} PRIVATE "${copy}")
 endfunction()
 cmake_language(DEFER CALL use_feedback_source)
endif()
