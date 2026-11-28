package pe.edu.upn.smartroute.driver

import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Assert.assertEquals
import org.junit.Test
import pe.edu.upn.smartroute.driver.di.AppConfig

/** La identidad local solo confirma sesi├│n; el servidor impone roles, ownership y versi├│n. */
class AppConfigQaTest {
    @Test fun any_authenticated_driver_can_request_his_own_route_action() {
        assertTrue(AppConfig.canMutateQaRoute("DhsVx6tf5ybk4Vfy3LxAQLjfZFr1", "route-1"))
        assertTrue(AppConfig.canMutateQaRoute("another-active-driver", "route-2"))
        assertNull(AppConfig.qaWriteBlockReason("another-active-driver", "route-2"))
    }

    @Test fun missing_identity_or_route_is_rejected_without_leaking_uid() {
        assertFalse(AppConfig.canMutateQaRoute(null, "route-1"))
        assertFalse(AppConfig.canMutateQaRoute(" ", "route-1"))
        assertFalse(AppConfig.canMutateQaRoute("driver-1", ""))
        val reason = AppConfig.qaWriteBlockReason(null, "route-1")
        assertNotNull(reason)
        assertFalse(reason!!.contains("driver-1"))
    }

    @Test fun gateway_uses_public_authenticated_staging_url_not_old_qa_tag() {
        assertEquals(
            "https://smartroute-gateway-staging-913797829604.us-central1.run.app",
            AppConfig.GATEWAY_BASE_URL
        )
    }
}
