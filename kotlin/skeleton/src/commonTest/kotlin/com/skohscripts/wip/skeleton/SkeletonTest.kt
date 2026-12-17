package com.skohscripts.wip.skeleton

import kotlin.test.Test
import kotlin.test.assertEquals

class SkeletonTest {
    /** shared-kotlin R1: the common code compiles, and this common test runs, on every target of the build. */
    @Test
    fun suiteNameIsTheSameOnEveryTarget() {
        assertEquals("[wip]", SUITE_NAME)
    }
}
