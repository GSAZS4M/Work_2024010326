#!/usr/bin/env python3
import rospy
import tf2_ros
import geometry_msgs.msg
from turtlesim.msg import Pose
from tf.transformations import quaternion_from_euler


class PoseToTf(object):
    def __init__(self):
        self.first = True
        self.broadcaster = tf2_ros.TransformBroadcaster()
        self.sub = rospy.Subscriber('/turtle1/pose', Pose, self.callback, queue_size=1)

    def callback(self, pose):
        if self.first:                      # 第一帧作为 odom 原点
            self.ox, self.oy = pose.x, pose.y
            self.first = False

        t = geometry_msgs.msg.TransformStamped()
        t.header.stamp = rospy.Time.now()
        t.header.frame_id = 'odom'
        t.child_frame_id = 'base_link'
        t.transform.translation.x = pose.x - self.ox
        t.transform.translation.y = pose.y - self.oy
        t.transform.translation.z = 0.0
        q = quaternion_from_euler(0.0, 0.0, pose.theta)
        t.transform.rotation.x, t.transform.rotation.y = q[0], q[1]
        t.transform.rotation.z, t.transform.rotation.w = q[2], q[3]
        self.broadcaster.sendTransform(t)


if __name__ == '__main__':
    rospy.init_node('pose_to_tf')
    PoseToTf()
    rospy.spin()
