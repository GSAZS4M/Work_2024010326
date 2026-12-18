#!/usr/bin/env python3
import sys
import rospy
from beginner_tutorials.srv import AddTwoInts


def add_two_ints_client(x, y):
    rospy.wait_for_service('add_two_ints')
    try:
        proxy = rospy.ServiceProxy('add_two_ints', AddTwoInts)
        resp = proxy(x, y)
        return resp.sum
    except rospy.ServiceException as e:
        print("Service call failed: %s" % e)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("用法: %s [整数1] [整数2]" % sys.argv[0])
        sys.exit(1)
    x, y = int(sys.argv[1]), int(sys.argv[2])
    print("请求: %s + %s" % (x, y))
    print("结果: %s + %s = %s" % (x, y, add_two_ints_client(x, y)))

