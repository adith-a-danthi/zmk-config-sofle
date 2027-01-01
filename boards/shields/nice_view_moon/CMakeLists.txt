if(CONFIG_ZMK_DISPLAY AND CONFIG_NICE_VIEW_MOON_STATUS)
  zephyr_library_include_directories(${CMAKE_SOURCE_DIR}/include)
  zephyr_library_sources(art.c moon.c screen.c)
endif()
