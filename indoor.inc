// SAFMC: integrated downward optical flow over a planar floor.
// Gazebo truth is used only here to form sensor observations.
static uORB::Publication<sensor_optical_flow_s> flow_pub{ORB_ID(sensor_optical_flow)};
static uORB::PublicationMulti<distance_sensor_s> dist_pub{ORB_ID(distance_sensor)};
static uint64_t last = 0;
static matrix::Vector3d prev;
static gz::math::Quaterniond before;
static std::mt19937 gen{static_cast<unsigned>(atoi(getenv("SAFMC_SEED") ? getenv("SAFMC_SEED") : "17"))};
static std::normal_distribution<float> gaussian(0.f, 1.f);
if (!last || time_us - last >= 20000) {
    const float elapsed = (time_us - last) * 1e-6f;
    const double cos_tilt = q_nb.RotateVector(gz::math::Vector3d(0,0,1)).Z();
    // x500_base is mounted 0.24 m above the model origin along body up.
    const float slant = static_cast<float>(-position(2) / fmax(0.1,cos_tilt) + 0.24);
    if (last && elapsed < .15f && slant > .03f && cos_tilt > .5) {
        distance_sensor_s d{};
        d.timestamp = time_us;
        d.device_id = 1310988;
        d.type = distance_sensor_s::MAV_DISTANCE_SENSOR_LASER;
        d.orientation = distance_sensor_s::ROTATION_DOWNWARD_FACING;
        d.signal_quality = 100;
        d.min_distance = .03f;
        d.max_distance = 5.f;
        d.current_distance = slant + .005f * gaussian(gen);
        d.variance = .000025f;
        dist_pub.publish(d);
        const auto step = q_nb.RotateVectorReverse(gz::math::Vector3d(position(0)-prev(0),position(1)-prev(1),position(2)-prev(2)));
        const auto rotation = (before.Inverse()*q_nb).Euler();
        sensor_optical_flow_s f{};
        f.device_id = 1310989;
        f.timestamp = f.timestamp_sample = time_us;
        f.integration_timespan_us = time_us - last;
        f.pixel_flow[0] = static_cast<float>(rotation.X()-1.003*(step.Y()+0.24*rotation.X())/static_cast<double>(slant))+.005f*elapsed*gaussian(gen);
        f.pixel_flow[1] = static_cast<float>(rotation.Y()+1.003*(step.X()-0.24*rotation.Y())/static_cast<double>(slant))+.005f*elapsed*gaussian(gen);
        f.quality = 240;
        f.min_ground_distance = .03f;
        f.max_ground_distance = 5.f;
        f.max_flow_rate = 7.4f;
        flow_pub.publish(f);
    }
    before=q_nb;
    prev=position;
    last=time_us;
}
