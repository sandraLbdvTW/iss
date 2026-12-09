// ITS passes no ReID embeddings. Use NNLab's standard-library distance routines
// so the Python application can load the tracker without an extra OpenCV DLL.
#include "DeepSort/DistanceComputer.h"
#undef DEEPSORT_USING_OPENCV
#define DEEPSORT_USING_OPENCV 0
#include "DistanceComputer.cpp"
