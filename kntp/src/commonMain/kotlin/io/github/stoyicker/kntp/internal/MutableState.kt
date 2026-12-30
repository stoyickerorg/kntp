// Modified by kntp contributors.
package io.github.stoyicker.kntp.internal

import kotlinx.coroutines.Job

internal class MutableState(var job: Job? = null)
