#include "DeepSort/KalmanFilterManager.h"
#include "DeepSort/TrackController.h"
#include "DeepSort/TrackingStatus.h"
#include <cstdio>

#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C" __attribute__((visibility("default")))
#endif

struct Detection {
    float left, top, right, bottom, score;
    int label;
};

struct Observation {
    float left, top, right, bottom;
    int id, label;
};

namespace {
thread_local char error[512] = {};

DeepSort::DeepSortConfig its_config() {
    DeepSort::DeepSortConfig cfg;
    cfg.removeTracksNearBounds = false;
    cfg.max_time = 5;
    cfg.init_conf = 0.5f;
    // The adapter reserves label 0 for pedestrians, the rest use t_init = 3.
    cfg.class_min_detection_durations = {5};
    cfg.class_thresholds = {0.2f};
    cfg.class_track_init_thresholds = {0.2f};
    return cfg;
}

struct Tracker {
    DeepSort::DeepSortConfig config = its_config();
    DeepSort::TrackingStatus status;
    DeepSort::KalmanFilterManager filters;
    DeepSort::Matcher matcher{config};
    DeepSort::TrackController controller{config};
    int64_t frame_id = 0;
};
}

API const char* ds_error() noexcept { return error; }

API void* ds_create() noexcept {
    try { return new Tracker(); }
    catch (const std::exception& e) { std::snprintf(error, sizeof(error), "%s", e.what()); }
    return nullptr;
}

API void ds_destroy(Tracker* tracker) noexcept { delete tracker; }

API int ds_update(Tracker* tracker, const Detection* detections, int count,
                  Observation* output) noexcept {
    try {
        DeepSort::Detector::dets_type boxes;
        boxes.reserve(count);
        for (int i = 0; i < count; ++i) {
            const auto& d = detections[i];
            DeepSort::Bbox::underlying_type rect = {d.left, d.top, d.right - d.left, d.bottom - d.top};
            boxes.emplace_back(std::make_shared<DeepSort::Bbox>(rect, d.score), d.label);
        }

        // The tracking stages of NNLab/DeepSort/src/DeepSort/MOTLogic.cpp.
        // Like ITSVehiclesAndPedestrians, this task supplies only a detector.
        tracker->filters.predict();
        const auto match = tracker->matcher.match(boxes, {}, tracker->status, tracker->filters);
        tracker->controller.updateTrackingStatus(match, tracker->status, tracker->frame_id++);
        tracker->filters.update(tracker->status, tracker->config);

        const auto ids = tracker->status.ids();
        const auto labels = tracker->status.labels();
        const auto states = tracker->status.states();
        const auto ages = tracker->status.times_since_match();
        const auto measured = tracker->status.last_matched_bboxes();
        int visible = 0;
        for (size_t j = 0; j < ids.size(); ++j) {
            if (states[j] != DeepSort::CONFIRMED || ages[j] != 1) continue;
            // Return the observed, mask-validated rectangle, so an extrapolated
            // position can never produce a passage outside the user's polygon.
            const auto b = measured[j]->tlbr();
            output[visible++] = {b[0], b[1], b[2], b[3], int(ids[j]), int(labels[j])};
        }
        return visible;
    }
    catch (const std::exception& e) { std::snprintf(error, sizeof(error), "%s", e.what()); }
    return -1;
}
