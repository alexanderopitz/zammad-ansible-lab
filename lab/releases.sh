# shellcheck shell=bash disable=SC2034 # used by e2e.sh and demo.sh
# The two Zammad releases that the lab installs and updates to.
# The weekly end-to-end test overrides them to try the newest release.
OLD=${LAB_OLD:-v17.7.1}
OLD_SHA256=${LAB_OLD_SHA256:-da594a8cad83a21ba9f2c27ddb40290b707cf52ac0de2f7dff45ecfc34265d60}
NEW=${LAB_NEW:-v17.7.2}
NEW_SHA256=${LAB_NEW_SHA256:-e6a403b2c4faa4f333c3ed7a97179c155bbf565d4bf1d35dcee9e667ac84fbba}
